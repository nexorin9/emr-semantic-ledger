import React from 'react'

const SignoffExport: React.FC = () => {
  const handleExport = async () => {
    try {
      const response = await fetch('http://127.0.0.1:8000/api/signoff/pdf', {
        method: 'GET',
      })

      if (!response.ok) {
        throw new Error('Failed to generate PDF')
      }

      const blob = await response.blob()
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      const date = new Date().toISOString().split('T')[0].replace(/-/g, '')
      a.download = `signoff_${date}.pdf`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (error) {
      console.error('Failed to export PDF:', error)
      alert('导出失败，请确保后端服务已启动')
    }
  }

  return (
    <div className="signoff-export">
      <button onClick={handleExport} style={{
        padding: '12px 24px',
        fontSize: '16px',
        backgroundColor: '#52c41a',
        color: 'white',
        border: 'none',
        borderRadius: '4px',
        cursor: 'pointer',
      }}>
        导出 PDF 会签单
      </button>
    </div>
  )
}

export default SignoffExport