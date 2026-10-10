import { useCallback, useEffect, useState } from 'react'
import { Stethoscope, Users } from 'lucide-react'
import {
  assignDoctorToPatient,
  assignNurseToWard,
  createDoctor,
  createNurse,
  getAllPatients,
  getDoctorAssignments,
  getDoctors,
  getNurseAssignments,
  getNurses,
  unassignDoctorFromPatient,
  unassignNurseFromWard,
} from '../../services/adminApi'
import type { AdminPatient, DoctorAssignment, NurseAssignment, StaffMember } from '../../types/admin'

const emptyStaffForm = { email: '', full_name: '', password: '', ward: '' }

export default function StaffAssignmentPanel() {
  const [doctors, setDoctors] = useState<StaffMember[]>([])
  const [nurses, setNurses] = useState<StaffMember[]>([])
  const [activePatients, setActivePatients] = useState<AdminPatient[]>([])
  const [doctorAssignments, setDoctorAssignments] = useState<DoctorAssignment[]>([])
  const [nurseAssignments, setNurseAssignments] = useState<NurseAssignment[]>([])

  const [doctorForm, setDoctorForm] = useState(emptyStaffForm)
  const [nurseForm, setNurseForm] = useState(emptyStaffForm)
  const [assignDoctorId, setAssignDoctorId] = useState('')
  const [assignPatientId, setAssignPatientId] = useState('')
  const [assignNurseId, setAssignNurseId] = useState('')
  const [assignWard, setAssignWard] = useState('')
  const [message, setMessage] = useState<string | null>(null)

  const refresh = useCallback(async () => {
    const [d, n, p, da, na] = await Promise.all([
      getDoctors(),
      getNurses(),
      getAllPatients('ACTIVE'),
      getDoctorAssignments(true),
      getNurseAssignments(true),
    ])
    setDoctors(d)
    setNurses(n)
    setActivePatients(p)
    setDoctorAssignments(da)
    setNurseAssignments(na)
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  const handleCreateDoctor = async (e: React.FormEvent) => {
    e.preventDefault()
    setMessage(null)
    try {
      await createDoctor({ email: doctorForm.email, full_name: doctorForm.full_name, password: doctorForm.password })
      setDoctorForm(emptyStaffForm)
      setMessage(`Doctor account created for ${doctorForm.email}.`)
      await refresh()
    } catch (err: any) {
      setMessage(err?.response?.data?.detail ?? 'Failed to create doctor account.')
    }
  }

  const handleCreateNurse = async (e: React.FormEvent) => {
    e.preventDefault()
    setMessage(null)
    try {
      await createNurse({
        email: nurseForm.email,
        full_name: nurseForm.full_name,
        password: nurseForm.password,
        ward: nurseForm.ward.trim() || undefined,
      })
      setNurseForm(emptyStaffForm)
      setMessage(`Nurse account created for ${nurseForm.email}.`)
      await refresh()
    } catch (err: any) {
      setMessage(err?.response?.data?.detail ?? 'Failed to create nurse account.')
    }
  }

  const handleAssignDoctor = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!assignDoctorId || !assignPatientId) return
    try {
      await assignDoctorToPatient(assignDoctorId, assignPatientId)
      setAssignDoctorId('')
      setAssignPatientId('')
      await refresh()
    } catch (err: any) {
      window.alert(err?.response?.data?.detail ?? 'Failed to assign doctor.')
    }
  }

  const handleAssignNurse = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!assignNurseId || !assignWard.trim()) return
    try {
      await assignNurseToWard(assignNurseId, assignWard.trim())
      setAssignNurseId('')
      setAssignWard('')
      await refresh()
    } catch (err: any) {
      window.alert(err?.response?.data?.detail ?? 'Failed to assign nurse.')
    }
  }

  return (
    <div className="space-y-6">
      {message && <p className="text-sm text-blue-700 bg-blue-50 border border-blue-100 rounded-lg px-3 py-2">{message}</p>}

      <div className="grid grid-cols-2 gap-6">
        {/* Create Doctor */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <div className="flex items-center gap-2 mb-3">
            <Stethoscope className="text-blue-600" size={18} />
            <h3 className="font-semibold text-gray-800 text-sm">Create Doctor Account</h3>
          </div>
          <form onSubmit={handleCreateDoctor} className="space-y-2">
            <input
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
              placeholder="Full name"
              value={doctorForm.full_name}
              onChange={e => setDoctorForm(f => ({ ...f, full_name: e.target.value }))}
            />
            <input
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
              placeholder="Email"
              value={doctorForm.email}
              onChange={e => setDoctorForm(f => ({ ...f, email: e.target.value }))}
            />
            <input
              type="password"
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
              placeholder="Password (min 8 chars)"
              value={doctorForm.password}
              onChange={e => setDoctorForm(f => ({ ...f, password: e.target.value }))}
            />
            <button type="submit" className="bg-blue-600 text-white rounded-lg px-3 py-2 text-xs font-medium hover:bg-blue-700">
              Create Doctor
            </button>
          </form>
        </div>

        {/* Create Nurse */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <div className="flex items-center gap-2 mb-3">
            <Users className="text-green-600" size={18} />
            <h3 className="font-semibold text-gray-800 text-sm">Create Nurse Account</h3>
          </div>
          <form onSubmit={handleCreateNurse} className="space-y-2">
            <input
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
              placeholder="Full name"
              value={nurseForm.full_name}
              onChange={e => setNurseForm(f => ({ ...f, full_name: e.target.value }))}
            />
            <input
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
              placeholder="Email"
              value={nurseForm.email}
              onChange={e => setNurseForm(f => ({ ...f, email: e.target.value }))}
            />
            <input
              type="password"
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
              placeholder="Password (min 8 chars)"
              value={nurseForm.password}
              onChange={e => setNurseForm(f => ({ ...f, password: e.target.value }))}
            />
            <input
              className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm"
              placeholder="Initial ward (optional)"
              value={nurseForm.ward}
              onChange={e => setNurseForm(f => ({ ...f, ward: e.target.value }))}
            />
            <button type="submit" className="bg-green-600 text-white rounded-lg px-3 py-2 text-xs font-medium hover:bg-green-700">
              Create Nurse
            </button>
          </form>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-6">
        {/* Doctor <-> Patient assignment */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h3 className="font-semibold text-gray-800 text-sm mb-3">Assign Doctor to Patient</h3>
          <form onSubmit={handleAssignDoctor} className="flex gap-2 mb-4">
            <select
              className="flex-1 border border-gray-200 rounded-lg px-2 py-2 text-xs"
              value={assignDoctorId}
              onChange={e => setAssignDoctorId(e.target.value)}
            >
              <option value="">Select doctor…</option>
              {doctors.map(d => <option key={d.id} value={d.id}>{d.full_name}</option>)}
            </select>
            <select
              className="flex-1 border border-gray-200 rounded-lg px-2 py-2 text-xs"
              value={assignPatientId}
              onChange={e => setAssignPatientId(e.target.value)}
            >
              <option value="">Select patient…</option>
              {activePatients.map(p => <option key={p.id} value={p.id}>{p.name} ({p.ward}/{p.bed_number})</option>)}
            </select>
            <button type="submit" className="bg-gray-800 text-white rounded-lg px-3 py-2 text-xs whitespace-nowrap">
              Assign
            </button>
          </form>
          <ul className="text-xs text-gray-600 space-y-1 max-h-48 overflow-y-auto">
            {doctorAssignments.map(a => (
              <li key={a.id} className="flex justify-between items-center border-b border-gray-50 pb-1">
                <span>{a.doctor_name} → {a.patient_name}</span>
                <button
                  onClick={() => unassignDoctorFromPatient(a.id).then(refresh)}
                  className="text-red-600 hover:underline"
                >
                  Unassign
                </button>
              </li>
            ))}
            {doctorAssignments.length === 0 && <li className="text-gray-400">No active assignments.</li>}
          </ul>
        </div>

        {/* Nurse <-> Ward assignment */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h3 className="font-semibold text-gray-800 text-sm mb-3">Assign Nurse to Ward</h3>
          <form onSubmit={handleAssignNurse} className="flex gap-2 mb-4">
            <select
              className="flex-1 border border-gray-200 rounded-lg px-2 py-2 text-xs"
              value={assignNurseId}
              onChange={e => setAssignNurseId(e.target.value)}
            >
              <option value="">Select nurse…</option>
              {nurses.map(n => <option key={n.id} value={n.id}>{n.full_name}</option>)}
            </select>
            <input
              className="flex-1 border border-gray-200 rounded-lg px-2 py-2 text-xs"
              placeholder="Ward (e.g. ICU-A)"
              value={assignWard}
              onChange={e => setAssignWard(e.target.value)}
            />
            <button type="submit" className="bg-gray-800 text-white rounded-lg px-3 py-2 text-xs whitespace-nowrap">
              Assign
            </button>
          </form>
          <ul className="text-xs text-gray-600 space-y-1 max-h-48 overflow-y-auto">
            {nurseAssignments.map(a => (
              <li key={a.id} className="flex justify-between items-center border-b border-gray-50 pb-1">
                <span>{a.nurse_name} → {a.ward}</span>
                <button
                  onClick={() => unassignNurseFromWard(a.id).then(refresh)}
                  className="text-red-600 hover:underline"
                >
                  Unassign
                </button>
              </li>
            ))}
            {nurseAssignments.length === 0 && <li className="text-gray-400">No active assignments.</li>}
          </ul>
        </div>
      </div>
    </div>
  )
}