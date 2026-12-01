export interface User {id:number;email:string;full_name:string;role:string;role_id:number;active:boolean;permissions?:string[]}
export interface Paginated<T=Record<string,unknown>> {items:T[];total:number;page:number;page_size:number}
export type AnyRecord = Record<string, any>
export interface Dashboard {assets:number;assets_affected:number;vulnerabilities:number;asset_vulnerabilities:number;kev_relevant:number;alerts_open:number;incidents_open:number;tickets_open:number;priorities:Record<string,number>;ticket_states:Record<string,number>;top_risks:AnyRecord[];last_sync:AnyRecord|null}
