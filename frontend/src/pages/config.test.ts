import {describe,it,expect} from 'vitest'
import {CONFIG} from './Resources'
describe('Resource UI contracts',()=>{
 it('includes essential asset and CVE forms',()=>{
  expect(CONFIG.assets.fields.some(f=>f.key==='criticality')).toBe(true)
  expect(CONFIG.vulnerabilities.fields.some(f=>f.key==='cve_id')).toBe(true)
 })
 it('keeps official KEV and EPSS records read-only',()=>{
  expect(CONFIG.kev_entries.fields).toHaveLength(0)
  expect(CONFIG.epss_scores.fields).toHaveLength(0)
 })
})
