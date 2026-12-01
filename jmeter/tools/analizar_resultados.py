#!/usr/bin/env python3
"""Generates a report ONLY from authentic JMeter JTL files in the output directory.
No results, users, durations or error rates are invented.
"""
from __future__ import annotations
import argparse
import csv
import html
import json
import math
import re
import statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

PATTERN=re.compile(r'^N(\d+)_R(\d+)\.jtl$')

def percentile(data: list[float], p: float)->float | None:
    if not data:return None
    seq=sorted(data)
    index=(len(seq)-1)*p
    left=int(math.floor(index));right=int(math.ceil(index))
    return round(seq[left]+(seq[right]-seq[left])*(index-left),2)

def parse_file(path:Path):
    with path.open('r',encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames or not {'elapsed','success','label','threadName','allThreads'}.issubset(reader.fieldnames):
            raise ValueError(f'JTL invalido ({path}): se requieren elapsed, success, label, threadName y allThreads en CSV')
        rows=list(reader)
    if not rows:raise ValueError(f'Sin muestras JTL: {path}')
    successes={'true','1','yes'}
    r=[]
    for sample in rows:
        latency=float(sample.get('elapsed') or 0)
        ok=(sample['success'].strip().lower() in successes)
        stamp = sample.get('timeStamp', '')
        r.append({'elapsed':latency,'ok':ok,'label':sample['label'],
                  'timestamp_ms': int(stamp) if stamp.isdecimal() else None,
                  'code':sample.get('responseCode',''),'message':sample.get('responseMessage',''),
                  'thread':sample.get('threadName',''),
                  'total_threads':int(sample.get('allThreads') or 0)})
    return r

def analyze(folder:Path, duration_sec:int, required_repetitions:int, mode:str='radar'):
    runs=[]
    for p in sorted(folder.glob('*.jtl')):
        m=PATTERN.match(p.name)
        if not m:continue
        n=int(m.group(1));rep=int(m.group(2))
        samples=parse_file(p)
        expected_modules=10 if mode=='modulos' else 5 if mode=='jdbc' else 3 if mode=='audit' else 1
        failures=sum(not s['ok'] for s in samples)
        unique_threads={s['thread'] for s in samples if s['thread']}
        peak_threads=max(s['total_threads'] for s in samples)
        labels={s['label'] for s in samples}
        missing=max(0,n-len(unique_threads))
        enough_labels=(len(labels)==expected_modules)
        all_users_exercised=(len(unique_threads)==n and peak_threads>=n and enough_labels)
        rows_by_label=defaultdict(list)
        for s in samples:rows_by_label[s['label']].append(s)
        timed = [row for row in samples if row['timestamp_ms'] is not None]
        observed = (max(row['timestamp_ms'] + row['elapsed'] for row in timed) - min(row['timestamp_ms'] for row in timed)) / 1000 if len(timed) == len(samples) else None
        runs.append({
            'N':n,'repeticion':rep,'archivo':p.name,'total_muestras':len(samples),
            'duracion_segundos':duration_sec,'usuarios_observados':len(unique_threads),
            'pico_hilos':peak_threads,'incompletas':missing,'fallos':failures,
            'modulos_cubiertos':len(labels),'modulos_esperados':expected_modules,
            'errores_pct':round(100*failures/len(samples),4),
            'duracion_observada_segundos': observed,
            'muestras_por_segundo': round(len(samples) / observed, 2) if observed else None,
            'p50_ms':percentile([s['elapsed'] for s in samples],.5),
            'p95_ms':percentile([s['elapsed'] for s in samples],.95),
            'p99_ms':percentile([s['elapsed'] for s in samples],.99),
            'max_ms':round(max(s['elapsed'] for s in samples),2),
            'cero_errores': failures==0 and all_users_exercised,
            'por_modulo':{k:{'muestras':len(v),'errores':sum(not e['ok'] for e in v),'p95_ms':percentile([e['elapsed'] for e in v],.95)} for k,v in sorted(rows_by_label.items())}
        })
    if not runs:raise ValueError(f'No hay N*_R*.jtl en {folder}. Ejecute primero los planes.')
    levelmap=defaultdict(list)
    for r in runs:levelmap[r['N']].append(r)
    levels=[]
    for n,reps in sorted(levelmap.items()):
        unique_reps={r['repeticion'] for r in reps}
        complete=(len(reps)>=required_repetitions and all(i in unique_reps for i in range(1,required_repetitions+1)))
        zero=complete and all(r['cero_errores'] for r in reps)
        elapsed = [r['duracion_observada_segundos'] for r in reps]
        levels.append({'N':n,'repeticiones':len(reps),'completas':complete,
                       'cero_errores_todas':zero,'muestras':sum(r['total_muestras'] for r in reps),
                       'errores':sum(r['fallos'] for r in reps),
                       'errores_pct':round(100*sum(r['fallos'] for r in reps)/sum(r['total_muestras'] for r in reps),4),
                       'p95_peor_ms':max(r['p95_ms'] for r in reps),'p99_peor_ms':max(r['p99_ms'] for r in reps),
                       'muestras_por_segundo':round(sum(r['total_muestras'] for r in reps)/sum(elapsed), 2) if all(elapsed) else None,
                       'pico_hilos_min':min(r['pico_hilos'] for r in reps),
                       'faltantes':sum(r['incompletas'] for r in reps)})
    confirmed=None;first_bad=None
    for level in levels:
        if level['cero_errores_todas']:
            confirmed=level['N']
        else:
            first_bad=level['N']
            break
    after_bad=any(l['cero_errores_todas'] for l in levels if first_bad is not None and l['N']>first_bad)
    if confirmed is None:status='No se confirma ningun nivel N con 0 % de errores y repeticiones completas.'
    elif first_bad is None:status=f'N >= {confirmed}: 0 % de errores en todos los niveles probados; el limite superior aun no fue encontrado.'
    else:status=f'N confirmado = {confirmed} usuarios concurrentes; primer nivel no conforme = {first_bad}. No extrapolar fuera de este ambiente.'
    return {'generado_utc':datetime.now(timezone.utc).isoformat(),'modo':mode,'duracion_segundos':duration_sec,
            'repeticiones_requeridas':required_repetitions,'N_confirmado':confirmed,
            'primer_nivel_no_conforme':first_bad,'observacion_orden_no_monotono':after_bad,
            'criterio':'0 % de fallos, todos los hilos observados, pico concurrente N, todos los modulos evaluados y repeticiones completas',
            'estado':status,'niveles':levels,'ejecuciones':runs}

def write(folder:Path,result):
    folder.mkdir(exist_ok=True,parents=True)
    (folder/'resultados_N.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    with (folder/'resumen_escalones.csv').open('w',newline='',encoding='utf-8-sig') as f:
        cols=['N','repeticiones','completas','cero_errores_todas','muestras','errores','errores_pct','p95_peor_ms','p99_peor_ms','muestras_por_segundo','pico_hilos_min','faltantes']
        w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows([{k:row[k] for k in cols} for row in result['niveles']])
    with (folder/'resultados_por_modulo.csv').open('w',newline='',encoding='utf-8-sig') as f:
        cols=['N','repeticion','modulo','muestras','errores','p95_ms']
        w=csv.DictWriter(f,fieldnames=cols);w.writeheader()
        for run in result['ejecuciones']:
            for label,metrics in run['por_modulo'].items():w.writerow({'N':run['N'],'repeticion':run['repeticion'],'modulo':label,**metrics})
    trs='\n'.join(f"<tr><td>{r['N']}</td><td>{r['repeticiones']}</td><td>{'Sí' if r['completas'] else 'No'}</td><td>{r['muestras']}</td><td>{r['errores']}</td><td>{r['errores_pct']:.4f}%</td><td>{r['p95_peor_ms']:.2f}</td><td>{r['p99_peor_ms']:.2f}</td><td>{r['muestras_por_segundo'] if r['muestras_por_segundo'] is not None else '—'}</td><td>{r['pico_hilos_min']}</td><td>{'Conforme' if r['cero_errores_todas'] else 'No conforme'}</td></tr>" for r in result['niveles'])
    all_labels='\n'.join(f"<tr><td>{r['N']}</td><td>{r['repeticion']}</td><td>{html.escape(k)}</td><td>{v['muestras']}</td><td>{v['errores']}</td><td>{v['p95_ms']}</td></tr>" for r in result['ejecuciones'] for k,v in r['por_modulo'].items())
    doc=f'''<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CyberRisk | Resultados JMeter</title><style>
body{{font-family:Arial,Helvetica,sans-serif;background:#fff;color:#111;max-width:1100px;margin:34px auto;padding:0 20px}}h1{{font-size:27px}}h2{{font-size:19px;margin-top:34px}}table{{border-collapse:collapse;width:100%;font-size:13px;margin-top:12px}}th,td{{border:1px solid #777;padding:7px;text-align:left}}th{{background:#ebebeb}}.muted{{color:#444}}.note{{border:1px solid #555;padding:12px}}@media print{{body{{margin:5mm}}}}
</style></head><body><h1>CyberRisk Intelligence — Resultados de carga con Apache JMeter</h1><p class="muted">Generado: {html.escape(result['generado_utc'])} · Modo: {html.escape(result['modo'])}</p><p class="note">{html.escape(result['estado'])}</p><p><b>Criterio:</b> {html.escape(result['criterio'])}. Se requieren {result['repeticiones_requeridas']} repeticiones con {result['duracion_segundos']} segundos por corrida. N representa hilos concurrentes del plan, no cuentas distintas.</p><h2>Evidencia de escalones (incluidos intermedios)</h2><table><thead><tr><th>N hilos</th><th>Corridas</th><th>Completas</th><th>Muestras</th><th>Fallos</th><th>% errores</th><th>p95 peor (ms)</th><th>p99 peor (ms)</th><th>Muestras/s</th><th>Máx. hilos simultáneos (mín.)</th><th>Estado</th></tr></thead><tbody>{trs}</tbody></table><h2>Medidas por módulo</h2><table><thead><tr><th>N</th><th>Repetición</th><th>Módulo</th><th>Muestras</th><th>Fallos</th><th>p95 (ms)</th></tr></thead><tbody>{all_labels}</tbody></table><h2>Alcance</h2><p>Los números provienen únicamente de los archivos JTL en el directorio. Este reporte NO es una captura de JMeter: las capturas de la interfaz con fondo claro deben tomarse aparte sobre la ejecución efectiva. Cero errores en una campaña no demuestra ausencia de colapso bajo cualquier condición; evaluar además latencias, CPU, memoria, conexiones PostgreSQL y duración.</p></body></html>'''
    (folder/'informe_blanco.html').write_text(doc,encoding='utf-8')
    notes=f"""# Resultado de capacidad — Radar KEV/EPSS\n\n{result['estado']}\n\n- Criterio: {result['criterio']}\n- Repeticiones por escalón: {result['repeticiones_requeridas']}\n- Duracion por corrida: {result['duracion_segundos']} segundos\n- N confirmado: {result['N_confirmado'] if result['N_confirmado'] is not None else 'Ninguno'}\n- Primer nivel no conforme: {result['primer_nivel_no_conforme'] if result['primer_nivel_no_conforme'] is not None else 'No observado'}\n\nPara interpretar N como capacidad estable, revisar latencias, recursos del servidor y tamaño de datos. Las muestras JTL respaldan únicamente este ambiente y configuración.\n"""
    (folder/'RESULTADO_N.md').write_text(notes,encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser(description='Analiza JTL reales y calcula N con 0 % de errores')
    p.add_argument('--directorio',required=True,type=Path)
    p.add_argument('--duracion',type=int,default=45)
    p.add_argument('--repeticiones',type=int,default=3)
    p.add_argument('--modo',choices=('radar','modulos','jdbc','audit'),default='radar')
    args=p.parse_args()
    result=analyze(args.directorio,args.duracion,args.repeticiones,args.modo)
    write(args.directorio,result)
    print(result['estado'])
    print('Evidencia:',args.directorio.resolve())
