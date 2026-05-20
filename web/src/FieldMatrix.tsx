import React from 'react'
import { FieldDefinition, EquivalenceResult } from './types'

interface FieldMatrixProps {
  sourceFields: FieldDefinition[]
  targetFields: FieldDefinition[]
  equivalenceResults: EquivalenceResult[]
}

const FieldMatrix: React.FC<FieldMatrixProps> = ({ sourceFields, targetFields, equivalenceResults }) => {
  const getResult = (sourceField: string, targetField: string): EquivalenceResult | undefined => {
    return equivalenceResults.find(r => r.source_field === sourceField && r.target_field === targetField)
  }

  const getCellStyle = (result?: EquivalenceResult) => {
    if (!result) return {}
    if (result.conflict_type === 'semantic_conflict') {
      return { backgroundColor: '#fff1f0', border: '1px solid #ff4d4f' }
    }
    if (result.conflict_type === 'missing_mapping') {
      return { backgroundColor: '#fff7e6', border: '1px solid #fa8c16' }
    }
    if (result.conflict_type === 'ambiguous') {
      return { backgroundColor: '#fffbe6', border: '1px solid #fadb14' }
    }
    return { backgroundColor: '#f6ffed', border: '1px solid #52c41a' }
  }

  const handleCellClick = (result?: EquivalenceResult) => {
    if (result) {
      alert(`字段: ${result.source_field} ↔ ${result.target_field}
评分: ${(result.score * 100).toFixed(0)}%
冲突类型: ${result.conflict_type}
建议: ${result.advice}`)
    }
  }

  return (
    <div className="field-matrix">
      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead>
          <tr>
            <th style={{ padding: '8px', border: '1px solid #d9d9d9', backgroundColor: '#f0f0f0' }}>
              源字段 \ 目标字段
            </th>
            {targetFields.map(tf => (
              <th key={tf.field_name} style={{ padding: '8px', border: '1px solid #d9d9d9', backgroundColor: '#f0f0f0', minWidth: 100 }}>
                {tf.field_name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sourceFields.map(sf => (
            <tr key={sf.field_name}>
              <td style={{ padding: '8px', border: '1px solid #d9d9d9', fontWeight: 'bold', backgroundColor: '#fafafa' }}>
                {sf.field_name}
              </td>
              {targetFields.map(tf => {
                const result = getResult(sf.field_name, tf.field_name)
                return (
                  <td
                    key={`${sf.field_name}-${tf.field_name}`}
                    style={{ padding: '8px', border: '1px solid #d9d9d9', cursor: 'pointer', ...getCellStyle(result) }}
                    onClick={() => handleCellClick(result)}
                  >
                    {result ? `${(result.score * 100).toFixed(0)}%` : '-'}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default FieldMatrix