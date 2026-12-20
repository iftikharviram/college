"use client"

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"
import { departmentsApi, teachersApi } from "@/lib/api"
import { Card, CardContent } from "@/components/ui/card"
import Button from "@/components/ui/button"
import Input from "@/components/ui/input"
import Select from "@/components/ui/select"
import { Modal } from "@/components/ui/modal"
import { Spinner } from "@/components/ui/spinner"
import { apiErrorMessage } from "@/lib/utils"
import { usePermission } from "@/lib/auth"
import type { Department, Teacher } from "@/lib/types"
import { Plus, Pencil, Trash2, Layers, Users, BookOpen, UserCheck } from "lucide-react"
import { toast } from "sonner"
import { PermissionGate } from "@/components/permission-gate"

const emptyForm = { name: "", code: "", description: "", head_teacher_id: "" }

function DepartmentsPageInner() {
  const queryClient = useQueryClient()
  const { can } = usePermission()
  const [showModal, setShowModal] = useState(false)
  const [editId, setEditId] = useState<number | null>(null)
  const [search, setSearch] = useState("")
  const [form, setForm] = useState(emptyForm)

  const { data: departments, isLoading } = useQuery({
    queryKey: ["departments"],
    queryFn: () => departmentsApi.list().then(r => r.data as Department[]),
  })

  // Head-teacher dropdown (only fetched when the user may see teachers at all).
  const { data: teachers } = useQuery({
    queryKey: ["teachers", "for-department-head"],
    queryFn: () => teachersApi.list({ limit: 500 }).then(r => r.data as Teacher[]),
    enabled: can("view_teacher"),
  })

  const createMutation = useMutation({
    mutationFn: (data: unknown) => departmentsApi.create(data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ["departments"] }); setShowModal(false); setForm(emptyForm); toast.success("Department created") },
    onError: (err) => toast.error(apiErrorMessage(err, "Failed")),
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: unknown }) => departmentsApi.update(id, data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ["departments"] }); setShowModal(false); setForm(emptyForm); setEditId(null); toast.success("Department updated") },
    onError: (err) => toast.error(apiErrorMessage(err, "Failed")),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => departmentsApi.delete(id),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ["departments"] }); toast.success("Department deleted") },
    onError: (err) => toast.error(apiErrorMessage(err, "Failed")),
  })

  const filtered = (departments || []).filter(d => {
    const q = search.trim().toLowerCase()
    if (!q) return true
    return d.name.toLowerCase().includes(q) || d.code.toLowerCase().includes(q)
  })

  function submit(e: React.FormEvent) {
    e.preventDefault()
    const payload = {
      name: form.name.trim(),
      code: form.code.trim().toUpperCase(),
      description: form.description.trim() || null,
      head_teacher_id: form.head_teacher_id ? Number(form.head_teacher_id) : null,
    }
    if (editId) updateMutation.mutate({ id: editId, data: payload })
    else createMutation.mutate(payload)
  }

  if (isLoading) return <Spinner />

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-bold">Departments</h1>
        <div className="flex items-center gap-3">
          <Input
            placeholder="Search name or code..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="w-56"
          />
          {can("create_department") && (
            <Button onClick={() => { setEditId(null); setForm(emptyForm); setShowModal(true) }}>
              <Plus className="w-4 h-4 mr-2" /> Add Department
            </Button>
          )}
        </div>
      </div>

      {filtered.length === 0 && (
        <Card>
          <CardContent className="py-12 text-center text-gray-500">
            <Layers className="w-10 h-10 mx-auto text-gray-300 mb-3" />
            <p className="text-sm">No departments found. Create one to organize classes and teachers.</p>
          </CardContent>
        </Card>
      )}

      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filtered.map(d => (
          <Card key={d.id}>
            <CardContent className="py-5">
              <div className="flex items-start justify-between">
                <div className="flex items-start gap-3">
                  <div className="p-2 bg-indigo-50 rounded-lg">
                    <Layers className="w-5 h-5 text-indigo-600" />
                  </div>
                  <div>
                    <h3 className="font-semibold">{d.name}</h3>
                    <p className="text-xs text-gray-500 font-mono">{d.code}</p>
                    {d.description && <p className="text-xs text-gray-400 mt-1">{d.description}</p>}
                    {d.head_teacher_name && (
                      <p className="text-xs text-gray-500 mt-2 flex items-center gap-1">
                        <UserCheck className="w-3.5 h-3.5 text-green-600" /> Head: {d.head_teacher_name}
                      </p>
                    )}
                    <div className="flex gap-3 mt-2 text-xs text-gray-500">
                      <span className="flex items-center gap-1"><BookOpen className="w-3.5 h-3.5" /> {d.class_count} class{d.class_count === 1 ? "" : "es"}</span>
                      <span className="flex items-center gap-1"><Users className="w-3.5 h-3.5" /> {d.teacher_count} teacher{d.teacher_count === 1 ? "" : "s"}</span>
                    </div>
                  </div>
                </div>
                {can("update_department") && (
                  <div className="flex gap-1">
                    <Button variant="ghost" size="sm" onClick={() => { setEditId(d.id); setForm({ name: d.name, code: d.code, description: d.description || "", head_teacher_id: d.head_teacher_id ? String(d.head_teacher_id) : "" }); setShowModal(true) }}><Pencil className="w-4 h-4" /></Button>
                    {can("delete_department") && (
                      <Button variant="ghost" size="sm" onClick={() => { if (confirm(`Delete department "${d.name}"? Classes and teachers keep their records but lose this link.`)) deleteMutation.mutate(d.id) }}><Trash2 className="w-4 h-4 text-red-500" /></Button>
                    )}
                  </div>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      <Modal open={showModal} onClose={() => setShowModal(false)} title={editId ? "Edit Department" : "Add Department"}>
        <form onSubmit={submit} className="space-y-4">
          <Input label="Department Name" placeholder="e.g. Information Technology" value={form.name} onChange={e => setForm(p => ({ ...p, name: e.target.value }))} required />
          <Input label="Code" placeholder="e.g. IT" value={form.code} onChange={e => setForm(p => ({ ...p, code: e.target.value }))} required />
          <Input label="Description" placeholder="e.g. Computing, software and networking" value={form.description} onChange={e => setForm(p => ({ ...p, description: e.target.value }))} />
          <Select
            label="Head of Department"
            placeholder="No head teacher"
            value={form.head_teacher_id}
            onChange={e => setForm(p => ({ ...p, head_teacher_id: e.target.value }))}
            options={(teachers || []).map(t => ({ value: t.id, label: `${t.first_name} ${t.last_name} (${t.employee_id})` }))}
          />
          <div className="flex justify-end gap-3 pt-2">
            <Button variant="secondary" type="button" onClick={() => setShowModal(false)}>Cancel</Button>
            <Button type="submit">{editId ? "Update" : "Create"}</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}

export default function DepartmentsPage() {
  return (
    <PermissionGate codename="view_department">
      <DepartmentsPageInner />
    </PermissionGate>
  )
}
