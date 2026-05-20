import React, { useState } from 'react'
import FieldMatrix from './FieldMatrix'
import SignoffExport from './SignoffExport'
import { FieldDefinition, EquivalenceResult } from './types'
import './App.css'

const App: React.FC = () => {
  const [sourceFields, setSourceFields] = useState<FieldDefinition[]>([])
  const [targetFields, setTargetFields] = useState<FieldDefinition[]>([])
  const [results, setResults] = useState<EquivalenceResult[]>([])
  const [loading, setLoading] = useState(false)

  const handleSourceUpload = async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('system', 'source')

    try {
      const response = await fetch('http://127.0.0.1:8000/api/parse', {
        method: 'POST',
        body: formData,
      })
      const data = await response.json()
      if (data.fields) {
        setSourceFields(data.fields)
      }
    } catch (error) {
      console.error('Failed to parse source file:', error)
    }
  }

  const handleTargetUpload = async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('system', 'target')

    try {
      const response = await fetch('http://127.0.0.1:8000/api/parse', {
        method: 'POST',
        body: formData,
      })
      const data = await response.json()
      if (data.fields) {
        setTargetFields(data.fields)
      }
    } catch (error) {
      console.error('Failed to parse target file:', error)
    }
  }

  const handleScore = async () => {
    if (sourceFields.length === 0 || targetFields.length === 0) {
      return
    }

    setLoading(true)
    try {
      const response = await fetch('http://127.0.0.1:8000/api/score', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ source_fields: sourceFields, target_fields: targetFields }),
      })
      const data = await response.json()
      if (data.results) {
        setResults(data.results)
      }
    } catch (error) {
      console.error('Failed to score:', error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>跨厂商病历语义对照台账</h1>
        <p>字段等价分析与会签确认系统</p>
      </header>

      <main className="app-main">
        <section className="upload-section">
          <div className="upload-card">
            <h2>源系统字段定义</h2>
            <input
              type="file"
              accept=".csv,.json,.xlsx"
              onChange={(e) => e.target.files?.[0] && handleSourceUpload(e.target.files[0])}
            />
            <p className="field-count">已加载: {sourceFields.length} 个字段</p>
          </div>

          <div className="upload-card">
            <h2>目标系统字段定义</h2>
            <input
              type="file"
              accept=".csv,.json,.xlsx"
              onChange={(e) => e.target.files?.[0] && handleTargetUpload(e.target.files[0])}
            />
            <p className="field-count">已加载: {targetFields.length} 个字段</p>
          </div>
        </section>

        <section className="action-section">
          <button onClick={handleScore} disabled={loading || sourceFields.length === 0 || targetFields.length === 0}>
            {loading ? '分析中...' : '开始语义评分'}
          </button>
        </section>

        {results.length > 0 && (
          <>
            <section className="matrix-section">
              <h2>冲突矩阵</h2>
              <FieldMatrix
                sourceFields={sourceFields}
                targetFields={targetFields}
                equivalenceResults={results}
              />
            </section>

            <section className="export-section">
              <SignoffExport />
            </section>
          </>
        )}
      </main>
    </div>
  )
}

export default App