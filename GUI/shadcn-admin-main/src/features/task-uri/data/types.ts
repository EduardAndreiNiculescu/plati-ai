export type Prioritate = 'urgent' | 'mediu' | 'scazut'
export type StatusTask = 'activ' | 'finalizat'

export type TaskItem = {
  id: string
  titlu_task: string
  context_detaliat: string | null
  data_limita: string
  ora_limita: string | null
  prioritate: Prioritate
  status_task: StatusTask
  sursa: string | null
  creat_la: string
}
