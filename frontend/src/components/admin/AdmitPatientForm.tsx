import { useState } from 'react'
import { UserPlus } from 'lucide-react'
import { admitPatient } from '../../services/adminApi'
import type { AdminPatient } from '../../types/admin'
import DocumentUploader from './DocumentUploader'

interface AdmitPatientFormProps {
  onAdmitted: (patient: AdminPatient) => void
}

const emptyForm = {
  name: '',
  age: '',
  gender: 'F',
  ward: '',
  bed_number: '',
  diagnosis: '',
  patient_code: '',
}

export default function AdmitPatientForm({ onAdmitted }: AdmitPatientFormProps) {
  const [form, setForm] = useState(emptyForm)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  // Phase 7 — holds the just-admitted patient while documentation is
  // uploaded, before handing control back to the parent via onAdmitted.
  const [admittedPatient, setAdmittedPatient] = useState<AdminPatient | null>(null)

  const update = (field: keyof typeof emptyForm) => (
    e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>
  ) => setForm(prev => ({ ...prev, [field]: e.target.value }))

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setSuccess(null)

    if (!form.name.trim() || !form.age || !form.ward.trim() || !form.bed_number.trim()) {
      setError('Name, age, ward, and bed number are required.')
      return
    }

    setSubmitting(true)
    try {
      const patient = await admitPatient({
        name: form.name.trim(),
        age: Number(form.age),
        gender: form.gender,
        ward: form.ward.trim(),
        bed_number: form.bed_number.trim(),
        diagnosis: form.diagnosis.trim() || undefined,
        patient_code: form.patient_code.trim() || undefined,
      })
      setSuccess(`Admitted ${patient.name} (${patient.patient_code}) to ${patient.ward} / bed ${patient.bed_number}. Add documentation below, then click Done.`)
      setForm(emptyForm)
      setAdmittedPatient(patient)
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? 'Failed to admit patient.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-6 max-w-2xl">
      <div className="flex items-center gap-2 mb-4">
        <UserPlus className="text-blue-600" size={20} />
        <h2 className="font-semibold text-gray-800">Admit Patient</h2>
      </div>

      {!admittedPatient && (
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="text-xs text-gray-500">Full name *</label>
            <input
              className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
              value={form.name}
              onChange={update('name')}
              placeholder="Jane Doe"
            />
          </div>
          <div>
            <label className="text-xs text-gray-500">Age *</label>
            <input
              type="number"
              min={1}
              max={130}
              className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
              value={form.age}
              onChange={update('age')}
              placeholder="55"
            />
          </div>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="text-xs text-gray-500">Gender *</label>
            <select
              className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
              value={form.gender}
              onChange={update('gender')}
            >
              <option value="F">Female</option>
              <option value="M">Male</option>
              <option value="Other">Other</option>
            </select>
          </div>
          <div>
            <label className="text-xs text-gray-500">Patient code (optional)</label>
            <input
              className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
              value={form.patient_code}
              onChange={update('patient_code')}
              placeholder="Auto-generated if left blank"
            />
          </div>
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="text-xs text-gray-500">Ward *</label>
            <input
              className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
              value={form.ward}
              onChange={update('ward')}
              placeholder="ICU-A"
            />
          </div>
          <div>
            <label className="text-xs text-gray-500">Bed number *</label>
            <input
              className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
              value={form.bed_number}
              onChange={update('bed_number')}
              placeholder="12"
            />
          </div>
        </div>

        <div>
          <label className="text-xs text-gray-500">Documentation / admission notes</label>
          <textarea
            className="mt-1 w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
            rows={3}
            value={form.diagnosis}
            onChange={update('diagnosis')}
            placeholder="Suspected sepsis secondary to..."
          />
        </div>

     {error && <p className="text-sm text-red-600">{error}</p>}

        <button
          type="submit"
          disabled={submitting}
          className="bg-blue-600 text-white rounded-lg px-4 py-2 text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
        >
          {submitting ? 'Admitting…' : 'Admit Patient'}
        </button>
      </form>
      )}

      {success && <p className="text-sm text-green-600">{success}</p>}

      {admittedPatient && (
        <div className="space-y-4">
          <DocumentUploader patientId={admittedPatient.id} />
          <button
            type="button"
            onClick={() => {
              const p = admittedPatient
              setAdmittedPatient(null)
              setSuccess(null)
              onAdmitted(p)
            }}
            className="text-xs text-gray-600 border border-gray-200 rounded-lg px-4 py-2 hover:bg-gray-50"
          >
            Done — Return to Overview
          </button>
        </div>
      )}
    </div>
  )
}