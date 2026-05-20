export interface FieldDefinition {
  field_name: string
  field_type: string
  field_description: string
  table_name: string
  system_name: 'source' | 'target'
}

export interface EquivalenceResult {
  source_field: string
  target_field: string
  score: number
  conflict_type: 'semantic_conflict' | 'missing_mapping' | 'ambiguous' | 'none'
  advice: string
}

export interface ParseResponse {
  fields: FieldDefinition[]
}

export interface ScoreResponse {
  results: EquivalenceResult[]
}