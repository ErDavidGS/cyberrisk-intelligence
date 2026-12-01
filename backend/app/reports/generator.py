"""Three real document formats, all driven by one authorized DB snapshot."""
from datetime import datetime, timedelta, timezone
from io import BytesIO
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import entities as m
from app.services.radar import dashboard, radar_rows


SPANISH = {
    'Operational Vulnerability & Response Report':'Informe operacional de vulnerabilidades y respuesta',
    'Executive Risk & Remediation Report':'Informe ejecutivo de riesgo y remediación',
    'Authorized Access & Audit Report':'Informe de accesos y auditoría',
    'All history':'Todo el historial', 'Present':'Actualidad', 'Asset':'Activo', 'YES':'SÍ', 'NO':'NO',
    'Time (UTC)':'Fecha (UTC)', 'User ID':'ID de usuario', 'Role':'Rol', 'Module':'Módulo', 'Action':'Acción',
    'Resource':'Recurso', 'Outcome':'Resultado', 'HTTP method':'Método HTTP', 'HTTP status':'Código HTTP',
    'Correlation ID':'ID de correlación', 'Exported audit events':'Eventos exportados', 'Audit events':'Eventos de auditoría',
    'Priority':'Prioridad', 'Risk score':'Puntuación de riesgo', 'Finding state':'Estado del hallazgo',
    'Ticket ID':'ID de ticket', 'Title':'Título', 'Status':'Estado', 'Assignee':'Asignado a', 'Deadline':'Vencimiento',
    'Unspecified':'Sin especificar', 'Record distribution by category':'Distribución de registros por categoría',
    'Count':'Cantidad', 'Generated At':'Generado (UTC)', 'Author':'Autor', 'Period':'Período', 'Note':'Nota',
    'Operational KPIs':'Indicadores operacionales', 'Distribution':'Distribución', 'Detailed Records':'Registros detallados',
    'CyberRisk Intelligence | Generated from the application database':'CyberRisk Intelligence | Base de datos de la aplicación',
    'CyberRisk Intelligence | Generated from persisted records':'CyberRisk Intelligence | Registros persistidos',
    'Page':'Página', 'No records in selected scope':'Sin registros para el alcance seleccionado',
    'Overview':'Resumen', 'Generated UTC':'Generado (UTC)', 'Responsible':'Responsable', 'Indicator':'Indicador',
    'Value':'Valor', 'Records':'Registros', 'Charts':'Gráficos', 'Category':'Categoría', 'Record distribution':'Distribución de registros',
    'KPIs derived from persisted CyberRisk records. Missing external scores are not imputed.':
        'Indicadores de registros persistidos. Los valores externos ausentes se conservan como tales.',
    'All-time KPIs from persisted records; detailed rows filtered by creation/detection date when a period is selected. KEV and EPSS are distinct measurements.':
        'Indicadores históricos. El período filtra los registros por su fecha de creación o detección. KEV y EPSS son medidas distintas.',
    'tickets_overdue':'Tickets vencidos', 'mean_remediation_hours':'Promedio de horas de remediación',
    'incidents_open':'Incidentes abiertos', 'assets':'Activos', 'assets_affected':'Activos afectados',
    'vulnerabilities':'Vulnerabilidades', 'asset_vulnerabilities':'Asociaciones CVE', 'kev_relevant':'Entradas KEV del inventario',
    'alerts_open':'Alertas abiertas', 'tickets_open':'Tickets abiertos', 'critical':'Crítico', 'high':'Alto', 'medium':'Medio',
    'low':'Bajo', 'open':'Abierto', 'in_progress':'En progreso', 'resolved':'Resuelto', 'closed':'Cerrado',
    'ok':'Éxito', 'warning':'Advertencia', 'denied':'Denegado', 'error':'Error',
}


def label(language, text):
    return SPANISH.get(text, text) if language == 'es' else text


def snapshot(db:Session, kind:str, owner:str, date_from:str|None=None, date_to:str|None=None, language:str='en'):
    title={'operational':'Operational Vulnerability & Response Report','management':'Executive Risk & Remediation Report','audit':'Authorized Access & Audit Report'}[kind]
    generated=datetime.now(timezone.utc).isoformat(timespec='seconds')
    data={'title':title,'kind':kind,'generated_at':generated,'author':owner,'language':language,
          'period':f'{date_from or label(language,"All history")} — {date_to or label(language,"Present")}',
          'filters':{'date_from':date_from,'date_to':date_to},'metrics':{},'chart':{},'columns':[],'rows':[],
          'note':'KPIs derived from persisted CyberRisk records. Missing external scores are not imputed.'}
    if kind=='audit':
        stmt=select(m.AuditLog).order_by(m.AuditLog.id.desc()).limit(2500)
        if date_from:stmt=stmt.where(m.AuditLog.created_at>=datetime.fromisoformat(date_from))
        if date_to:
            end = datetime.fromisoformat(date_to)
            stmt = stmt.where(m.AuditLog.created_at < end + timedelta(days=1)) if len(date_to) == 10 else stmt.where(m.AuditLog.created_at <= end)
        logs=db.scalars(stmt).all()
        data['metrics']={'Exported audit events':len(logs)}
        data['chart']={'Audit events':len(logs)}
        data['columns']=['Time (UTC)','User ID','Role','Module','Action','Resource','Outcome','HTTP method','HTTP status','Correlation ID','IP']
        data['rows']=[[str(x.created_at),x.user_id,x.role,x.module,x.action,x.resource,label(language,x.outcome),
                      x.http_method,x.status_code,x.correlation_id,x.ip_address] for x in logs]
    else:
        info=dashboard(db)
        data['metrics']={k:v for k,v in info.items() if isinstance(v,(int,float,str)) and v is not None}
        risk_rows=radar_rows(db,2500)
        data['chart']={p:sum(r['priority']==p for r in risk_rows) for p in ('critical','high','medium','low')}
        data['note']='All-time KPIs from persisted records; detailed rows filtered by creation/detection date when a period is selected. KEV and EPSS are distinct measurements.'
        if kind=='operational':
            data['columns']=['Asset','CVE','CVSS','KEV','EPSS','Priority','Risk score','Finding state']
            filtered=[r for r in risk_rows if (not date_from or (r['detected_at'] or '')[:10]>=date_from[:10]) and (not date_to or (r['detected_at'] or '')[:10]<=date_to[:10])]
            data['rows']=[[r['asset'],r['cve_id'],r['cvss'],label(language,'YES' if r['kev'] else 'NO'),r['epss'],
                           label(language,r['priority']),r['risk_score'],label(language,r['status'])] for r in filtered]
        else:
            data['columns']=['Ticket ID','Title','Status','Priority','Assignee','Deadline']
            tickets=list(db.scalars(select(m.Ticket).order_by(m.Ticket.id.desc()).limit(2500)))
            filtered=[r for r in tickets if (not date_from or str(r.created_at)[:10]>=date_from[:10]) and (not date_to or str(r.created_at)[:10]<=date_to[:10])]
            data['rows']=[[r.id,r.title,label(language,r.status),label(language,r.priority),r.assignee,
                           str(r.due_at or label(language,'Unspecified'))] for r in filtered]
    for key in ('title','note'):
        data[key] = label(language, data[key])
    for key in ('metrics','chart'):
        data[key] = {label(language, name): value for name, value in data[key].items()}
    data['columns'] = [label(language, column) for column in data['columns']]
    return data


def chart_png(data):
    # The same distribution is exported in PDF, Word and native Excel charts.
    from matplotlib.figure import Figure
    fig=Figure(figsize=(8,2.6),dpi=155,facecolor='white')
    ax=fig.subplots()
    names=list(data['chart']); values=list(data['chart'].values())
    ax.bar(names,values)
    ax.set_title(label(data['language'],'Record distribution by category'),fontsize=12)
    ax.set_ylabel(label(data['language'],'Count'))
    ax.tick_params(axis='both',labelsize=9)
    fig.tight_layout()
    buffer=BytesIO();fig.savefig(buffer,format='png',dpi=155);return buffer.getvalue()

def build_pdf(data):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, Image
    from reportlab.lib.units import mm
    from xml.sax.saxutils import escape
    t = lambda text: label(data['language'], text)
    b=BytesIO()
    document=SimpleDocTemplate(b,pagesize=landscape(A4),rightMargin=14*mm,leftMargin=14*mm,topMargin=16*mm,bottomMargin=16*mm)
    styles=getSampleStyleSheet(); story=[Paragraph(escape(data['title']),styles['Title']),Spacer(1,9)]
    for k in ('generated_at','author','period','note'):
        story.append(Paragraph(f'<b>{t(k.replace("_"," ").title())}:</b> {escape(str(data[k]))}',styles['Normal']))
    story.append(Spacer(1,12))
    story.append(Paragraph(t('Operational KPIs'),styles['Heading2']))
    for k,v in data['metrics'].items():story.append(Paragraph(f'{escape(str(k))}: {escape(str(v))}',styles['Normal']))
    story.append(Spacer(1,12));story.append(Paragraph(t('Distribution'),styles['Heading2']))
    story.append(Image(BytesIO(chart_png(data)),width=165*mm,height=54*mm))
    story.append(Spacer(1,12));story.append(Paragraph(t('Detailed Records'),styles['Heading2']))
    def page(canvas,doc):
        canvas.setFont('Helvetica',8)
        canvas.drawString(15*mm,8*mm,t('CyberRisk Intelligence | Generated from the application database'))
        canvas.drawRightString(280*mm,8*mm,f'{t("Page")} {doc.page}')
    rows=[[Paragraph(escape(str(cell or '')),styles['Normal']) for cell in data['columns']]]
    # Fit large tables with a bounded number of cells per page, avoiding oversized paragraphs.
    for raw in data['rows'][:2000]:
        rows.append([Paragraph(escape(str(v if v is not None else '—')[:180]),styles['Normal']) for v in raw])
    if len(rows)==1:rows.append([Paragraph(t('No records in selected scope'),styles['Normal'])]+['']*(len(data['columns'])-1))
    table=Table(rows,repeatRows=1,colWidths=[(267*mm)/len(data['columns'])]*len(data['columns']),hAlign='LEFT')
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#123047')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.whitesmoke,colors.white]),('GRID',(0,0),(-1,-1),0.3,colors.HexColor('#d0d7df')),('VALIGN',(0,0),(-1,-1),'TOP'),('FONTSIZE',(0,0),(-1,-1),7),('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4)]))
    story.append(table)
    document.build(story,onFirstPage=page,onLaterPages=page)
    return b.getvalue()


def build_docx(data):
    from docx import Document
    from docx.shared import Inches, Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    t = lambda text: label(data['language'], text)
    doc=Document();doc.add_heading(data['title'],0)
    for k in ('generated_at','author','period','note'):doc.add_paragraph(f'{t(k.replace("_"," ").title())}: {data[k]}')
    doc.add_heading(t('Operational KPIs'),level=2)
    for k,v in data['metrics'].items():doc.add_paragraph(f'{k}: {v}')
    doc.add_heading(t('Distribution'),level=2)
    doc.add_picture(BytesIO(chart_png(data)),width=Inches(6.2))
    doc.add_heading(t('Detailed Records'),level=2)
    table=doc.add_table(rows=1,cols=len(data['columns']));table.style='Light Shading Accent 1'
    for i,c in enumerate(data['columns']):table.rows[0].cells[i].text=c
    for raw in data['rows'][:5000]:
        cells=table.add_row().cells
        for i,v in enumerate(raw):cells[i].text=str(v if v is not None else '—')
    section=doc.sections[0];section.footer.paragraphs[0].text=t('CyberRisk Intelligence | Generated from persisted records')
    b=BytesIO();doc.save(b);return b.getvalue()


def build_xlsx(data):
    from openpyxl import Workbook
    from openpyxl.styles import PatternFill,Font,Alignment
    from openpyxl.utils import get_column_letter
    from openpyxl.chart import BarChart,Reference
    t = lambda text: label(data['language'], text)
    wb=Workbook();ws=wb.active;ws.title=t('Overview')
    ws.append([data['title']]);ws.append([t('Generated UTC'),data['generated_at']]);ws.append([t('Responsible'),data['author']]);ws.append([t('Period'),data['period']]);ws.append([t('Note'),data['note']]);ws.append([]);ws.append([t('Indicator'),t('Value')])
    ws['B3'].data_type = 's'
    for k,v in data['metrics'].items():ws.append([k,v])
    for cell in ws[7]:cell.fill=PatternFill('solid',fgColor='143A55');cell.font=Font(bold=True,color='FFFFFF')
    ws.column_dimensions['A'].width=44;ws.column_dimensions['B'].width=45
    sheet=wb.create_sheet(t('Records'));sheet.append(data['columns'])
    for row_index, raw in enumerate(data['rows'], start=2):
        sheet.append([v if v is not None else '' for v in raw])
        for cell in sheet[row_index]:
            if cell.data_type == 'f':
                cell.data_type = 's'
    sheet.freeze_panes='A2';sheet.auto_filter.ref=sheet.dimensions
    for cell in sheet[1]:cell.fill=PatternFill('solid',fgColor='143A55');cell.font=Font(bold=True,color='FFFFFF')
    for c in range(1,len(data['columns'])+1):sheet.column_dimensions[get_column_letter(c)].width=25
    charts=wb.create_sheet(t('Charts'))
    charts.append([t('Category'),t('Count')])
    for k,v in data['chart'].items():charts.append([k,v])
    charts.column_dimensions['A'].width=25;charts.column_dimensions['B'].width=18
    if data['chart']:
        graph=BarChart();graph.title=t('Record distribution');graph.y_axis.title=t('Count');graph.x_axis.title=t('Category')
        graph.add_data(Reference(charts,min_col=2,min_row=1,max_row=1+len(data['chart'])),titles_from_data=True)
        graph.set_categories(Reference(charts,min_col=1,min_row=2,max_row=1+len(data['chart'])))
        charts.add_chart(graph,'D2')
    b=BytesIO();wb.save(b);return b.getvalue()


def generate(data,format:str):
    return {'pdf':build_pdf,'docx':build_docx,'xlsx':build_xlsx}[format](data)
