/**
 * DocumentUploader.tsx
 * ======================
 * Phase 7. Uploads a documentation attachment for a given patient
 * (used right after Admit Patient, with the newly-created patient's id).
 */

import { useState } from 'react'
import { Upload, FileText } from 'lucide-react'
import { uploadPatientDocument } from '../../services/adminApi'
import type { PatientDocument } from '../../types/admin'

const DOCUMENT_TYPES = ['ADMISSION_NOTE', 'CONSENT_FORM', 'LAB_REPORT', 'IMAGING', 'INSURANCE', 'OTHER']

interface Props {
  patientId: string
  onUploaded?: (doc: PatientDocument) => void
}

export default function DocumentUploader({ patientId, onUploaded }: Props) {
  const [file, setFile] = useState<File | null>(null)
  const [documentType, setDocumentType] = useState(DOCUMENT_TYPES[0])
  const [notes, setNotes] = useState('')
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [uploaded, setUploaded] = useState<PatientDocument[]>([])

  const handleUpload = async () => {
    if (!file) {
      setError('Choose a file first.')
      return
    }
    setUploading(true)
    setError(null)
    try {
      const doc = await uploadPatientDocument(patientId, file, documentType, notes.trim() || undefined)
      setUploaded(prev => [...prev, doc])
      setFile(null)
      setNotes('')
      onUploaded?.(doc)
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? 'Failed to upload document.')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="border border-gray-200 rounded-lg p-4 space-y-3">
      <div className="flex items-center gap-2">
        <Upload size={16} className="text-blue-600" />
        <h4 className="text-sm font-semibold text-gray-700">Upload Documentation</h4>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <div>
          <label className="text-xs text-gray-500">Document type</label>
          <select
            className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
            value={documentType}
            onChange={e => setDocumentType(e.target.value)}
          >
            {DOCUMENT_TYPES.map(t => <option key={t} value={t}>{t.replace('_', ' ')}</option>)}
          </select>
        </div>
        <div>
          <label className="text-xs text-gray-500">File</label>
          <input
            type="file"
            className="mt-1 w-full text-xs"
            onChange={e => setFile(e.target.files?.[0] ?? null)}
          />
        </div>
      </div>

      <div>
        <label className="text-xs text-gray-500">Notes (optional)</label>
        <input
          className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
          value={notes}
          onChange={e => setNotes(e.target.value)}
          placeholder="e.g. signed by patient's next of kin"
        />
      </div>

      {error && <p className="text-xs text-red-600">{error}</p>}

      <button
        type="button"
        onClick={handleUpload}
        disabled={uploading || !file}
        className="text-xs bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white rounded-lg px-3 py-2"
      >
        {uploading ? 'Uploading…' : 'Upload Document'}
      </button>

      {uploaded.length > 0 && (
        <ul className="text-xs text-gray-600 space-y-1 pt-2 border-t border-gray-100">
          {uploaded.map(d => (
            <li key={d.id} className="flex items-center gap-1.5">
              <FileText size={12} className="text-gray-400" />
              {d.file_name} <span className="text-gray-400">({d.document_type})</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}