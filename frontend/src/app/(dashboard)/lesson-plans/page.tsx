"use client"

import { useMemo, useState } from "react"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { homeworkApi, lessonPlansApi } from "@/lib/api"
import { usePermission } from "@/lib/auth"
import { Card, CardContent, CardHeader } from "@/components/ui/card"
import Button from "@/components/ui/button"
import Input from "@/components/ui/input"
import Select from "@/components/ui/select"
import { Badge } from "@/components/ui/badge"
import { Modal } from "@/components/ui/modal"
import { Spinner } from "@/components/ui/spinner"
import { PermissionGate } from "@/components/permission-gate"
import { apiErrorMessage, formatDate } from "@/lib/utils"
import type { HomeworkAssignment, LessonPlan, SyllabusProgress } from "@/lib/types"
import { BookOpen, CheckCircle2, Pencil, Plus, Trash2 } from "lucide-react"
import { toast } from "sonner"

const emptyForm = {
  combo: "",
  chapter: "",
  topic: "",
  learning_objectives: "",
  planned_date: "",
  notes: "",
}

/**
 * Lesson planning: define the chapter/topic and objectives, schedule the
 * lesson, then tick it off as completed - the syllabus completion bars are
 * simply "completed lessons / planned lessons" per subject and class.
 */
function LessonPlansWorkspace() {
  const queryClient = useQueryClient()
  const { roleName } = usePermission()
  const isAdmin = roleName === "Admin"

  const [showForm, setShowForm] = useState(false)
  const [editing, setEditing] = useState<LessonPlan | null>(null)
  const [form, setForm] = useState(emptyForm)

  const combosQ = useQuery({
    queryKey: ["homework", "assigned"],
    queryFn: () => homeworkApi.assigned().then((r) => r.data as HomeworkAssignment[]),
  })

  const plansQ = useQuery({
    queryKey: ["lesson-plans"],
    queryFn: () => lessonPlansApi.list({ limit: 200 }).then((r) => r.data as LessonPlan[]),
  })

  const progressQ = useQuery({
    queryKey: ["lesson-plans", "progress"],
    queryFn: () => lessonPlansApi.progress().then((r) => r.data as SyllabusProgress[]),
  })

  const combos = combosQ.data ?? []

  const saveMutation = useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      editing ? lessonPlansApi.update(editing.id, data) : lessonPlansApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["lesson-plans"] })
      toast.success(editing ? "Lesson plan updated" : "Lesson plan created")
      setShowForm(false)
      setEditing(null)
      setForm(emptyForm)
    },
    onError: (err) => toast.error(apiErrorMessage(err, "Failed to save lesson plan")),
  })

  const completeMutation = useMutation({
    mutationFn: (plan: LessonPlan) => lessonPlansApi.update(plan.id, { status: "completed" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["lesson-plans"] })
      toast.success("Marked as completed")
    },
    onError: (err) => toast.error(apiErrorMessage(err, "Failed to update")),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => lessonPlansApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["lesson-plans"] })
      toast.success("Lesson plan deleted")
    },
    onError: (err) => toast.error(apiErrorMessage(err, "Failed to delete")),
  })

  const openCreate = () => {
    setEditing(null)
    setForm(emptyForm)
    setShowForm(true)
  }

  const openEdit = (plan: LessonPlan) => {
    setEditing(plan)
    setForm({
      combo: [plan.class_id, plan.section_id ?? "", plan.subject_id].join(":"),
      chapter: plan.chapter,
      topic: plan.topic ?? "",
      learning_objectives: plan.learning_objectives ?? "",
      planned_date: plan.planned_date,
      notes: plan.notes ?? "",
    })
    setShowForm(true)
  }

  const submit = () => {
    const [classId, sectionId, subjectId] = form.combo.split(":")
    if (!classId || !subjectId || !form.chapter.trim() || !form.planned_date) {
      toast.error("Class, subject, chapter and planned date are required")
      return
    }
    const payload: Record<string, unknown> = {
      class_id: Number(classId),
      section_id: sectionId ? Number(sectionId) : null,
      subject_id: Number(subjectId),
      chapter: form.chapter.trim(),
      topic: form.topic.trim() || null,
      learning_objectives: form.learning_objectives.trim() || null,
      planned_date: form.planned_date,
      notes: form.notes.trim() || null,
    }
    saveMutation.mutate(payload)
  }

  const comboLabel = (c: HomeworkAssignment) =>
    `${c.class_name ?? ""}-${c.section_name ?? ""} · ${c.subject_name ?? ""}`

  const sortedPlans = useMemo(() => {
    const rows = plansQ.data ?? []
    return [...rows].sort((a, b) => b.planned_date.localeCompare(a.planned_date))
  }, [plansQ.data])

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Lesson Planning</h1>
          <p className="text-sm text-gray-500 mt-1">
            Plan chapters and topics, schedule them, then record what was actually covered.
          </p>
        </div>
        <Button onClick={openCreate}>
          <Plus className="w-4 h-4 mr-2" /> New Lesson Plan
        </Button>
      </div>

      {progressQ.data && progressQ.data.length > 0 && (
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5 text-green-600" />
              <h2 className="font-semibold">Syllabus Completion</h2>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            {progressQ.data.map((row) => (
              <div key={`${row.class_id}-${row.section_id ?? "all"}-${row.subject_id}`}>
                <div className="flex items-center justify-between text-sm mb-1">
                  <span className="font-medium">
                    {row.class_name}
                    {row.section_name ? ` - ${row.section_name}` : ""} · {row.subject_name}
                  </span>
                  <span className="text-gray-500">
                    {row.completed}/{row.planned} lessons · {row.percentage}%
                  </span>
                </div>
                <div className="h-2 rounded-full bg-gray-100 overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all ${
                      row.percentage >= 75 ? "bg-green-500" : row.percentage >= 40 ? "bg-amber-500" : "bg-blue-500"
                    }`}
                    style={{ width: `${row.percentage}%` }}
                  />
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-blue-600" />
            <h2 className="font-semibold">My Lesson Plans</h2>
          </div>
        </CardHeader>
        <CardContent className="p-0">
          {plansQ.isLoading ? (
            <div className="py-8">
              <Spinner />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-gray-500 border-b">
                    <th className="px-4 py-2 font-medium">Planned</th>
                    <th className="px-4 py-2 font-medium">Class · Subject</th>
                    <th className="px-4 py-2 font-medium">Chapter / Topic</th>
                    <th className="px-4 py-2 font-medium">Status</th>
                    <th className="px-4 py-2 font-medium" />
                  </tr>
                </thead>
                <tbody>
                  {sortedPlans.map((plan) => (
                    <tr key={plan.id} className="border-b last:border-0 hover:bg-gray-50">
                      <td className="px-4 py-2.5 text-gray-500">{formatDate(plan.planned_date)}</td>
                      <td className="px-4 py-2.5">
                        {plan.class_name}
                        {plan.section_name ? ` - ${plan.section_name}` : ""}
                        <span className="text-gray-400"> · {plan.subject_name}</span>
                        {isAdmin && plan.teacher_name && (
                          <p className="text-xs text-gray-400">{plan.teacher_name}</p>
                        )}
                      </td>
                      <td className="px-4 py-2.5">
                        <p className="font-medium">{plan.chapter}</p>
                        {plan.topic && <p className="text-xs text-gray-500">{plan.topic}</p>}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge variant={plan.status === "completed" ? "success" : "info"}>{plan.status}</Badge>
                        {plan.completed_date && (
                          <p className="text-xs text-gray-400 mt-1">Done {formatDate(plan.completed_date)}</p>
                        )}
                      </td>
                      <td className="px-4 py-2.5 text-right whitespace-nowrap">
                        {plan.status !== "completed" && (
                          <button
                            onClick={() => completeMutation.mutate(plan)}
                            className="text-green-600 hover:underline text-xs mr-3 cursor-pointer"
                          >
                            Mark done
                          </button>
                        )}
                        <button
                          onClick={() => openEdit(plan)}
                          className="text-blue-600 hover:underline text-xs mr-3 cursor-pointer"
                        >
                          <Pencil className="w-3.5 h-3.5 inline" /> Edit
                        </button>
                        <button
                          onClick={() => deleteMutation.mutate(plan.id)}
                          className="text-red-600 hover:underline text-xs cursor-pointer"
                        >
                          <Trash2 className="w-3.5 h-3.5 inline" /> Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                  {sortedPlans.length === 0 && (
                    <tr>
                      <td colSpan={5} className="px-4 py-8 text-center text-gray-400">
                        No lesson plans yet - create your first one.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      <Modal
        open={showForm}
        onClose={() => setShowForm(false)}
        title={editing ? "Edit Lesson Plan" : "New Lesson Plan"}
      >
        <div className="space-y-4">
          <Select
            label="Class · Section · Subject"
            placeholder="Select one of your assigned combos"
            value={form.combo}
            onChange={(e) => setForm((p) => ({ ...p, combo: e.target.value }))}
            options={combos.map((c) => ({
              value: `${c.class_id}:${c.section_id}:${c.subject_id}`,
              label: comboLabel(c),
            }))}
          />
          <Input
            label="Chapter *"
            value={form.chapter}
            onChange={(e) => setForm((p) => ({ ...p, chapter: e.target.value }))}
            placeholder="e.g. Chapter 3 - Algebra"
          />
          <Input
            label="Topic"
            value={form.topic}
            onChange={(e) => setForm((p) => ({ ...p, topic: e.target.value }))}
            placeholder="e.g. Linear equations in one variable"
          />
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Learning objectives</label>
            <textarea
              value={form.learning_objectives}
              onChange={(e) => setForm((p) => ({ ...p, learning_objectives: e.target.value }))}
              rows={3}
              placeholder="What students should be able to do after this lesson"
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <Input
            label="Planned date *"
            type="date"
            value={form.planned_date}
            onChange={(e) => setForm((p) => ({ ...p, planned_date: e.target.value }))}
          />
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Notes</label>
            <textarea
              value={form.notes}
              onChange={(e) => setForm((p) => ({ ...p, notes: e.target.value }))}
              rows={2}
              className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setShowForm(false)}>
              Cancel
            </Button>
            <Button onClick={submit} loading={saveMutation.isPending}>
              {editing ? "Save changes" : "Create lesson plan"}
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}

export default function LessonPlansPage() {
  return (
    <PermissionGate codename="view_lessonplan">
      <LessonPlansWorkspace />
    </PermissionGate>
  )
}
