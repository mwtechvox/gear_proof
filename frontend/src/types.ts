export type Organization = { id: number; name: string; kind: 'MINE' | 'SUPPLIER' }
export type User = { id: number; username: string; organization: Organization }
export type Equipment = { id: number; code: string; name: string; meter_hours: number | null }
export type Passport = { id: number; serial: string; part_name: string; supplier: string; equipment_code: string | null; status: string }
