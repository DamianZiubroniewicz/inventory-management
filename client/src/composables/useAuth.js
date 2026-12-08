import { ref, computed } from 'vue'
import { api } from '../api'
import { useI18n } from './useI18n'

// Base user data (language-independent)
const baseUserData = {
  id: 1,
  email: 'john.doe@catalystcomponents.com',
  phone: '+1 (111) 111-1111',
  avatar: null,
  joinDate: '2022-03-15'
}

// Profile fields shown per locale. Only display strings live here.
const localizedProfile = {
  en: {
    name: 'John Doe',
    jobTitle: 'Operations Manager',
    department: 'Supply Chain Operations',
    location: 'San Francisco'
  },
  ja: {
    name: '田中 太郎',
    jobTitle: 'オペレーションマネージャー',
    department: 'サプライチェーン運営部',
    location: 'サンフランシスコ'
  }
}

// Mock tasks: language-independent state (status/priority/due date) lives in a
// single ref so delete/toggle survive locale changes. Titles are translated
// at read time from mockTaskTitles.
const mockTaskTitles = {
  1: { en: 'Review Q4 inventory levels', ja: '第4四半期の在庫レベルを確認' },
  2: { en: 'Approve Tokyo warehouse orders', ja: '東京倉庫の注文を承認' },
  3: { en: 'Update reorder points for Circuit Boards', ja: '回路基板の再注文点を更新' },
  4: { en: 'Review monthly spending report', ja: '月次支出レポートを確認' }
}

const MOCK_TASKS_KEY = 'inventory-app:mock-tasks:v1'

const seedMockTasks = () => [
  { id: 1, priority: 'high', dueDate: '2025-10-08', status: 'pending' },
  { id: 2, priority: 'medium', dueDate: '2025-10-06', status: 'pending' },
  { id: 3, priority: 'medium', dueDate: '2025-10-10', status: 'pending' },
  { id: 4, priority: 'low', dueDate: '2025-10-15', status: 'pending' }
]

// Only ids and status are stored (no titles, no personal data), so the
// translated titles are still resolved at read time.
// Shape: { deleted: number[], status: { [id]: 'pending' | 'completed' } }
const loadMockTaskState = () => {
  const tasksList = seedMockTasks()
  try {
    const saved = JSON.parse(window.localStorage.getItem(MOCK_TASKS_KEY) || 'null')
    if (!saved || typeof saved !== 'object') return tasksList
    const deleted = Array.isArray(saved.deleted) ? saved.deleted : []
    const overrides = saved.status && typeof saved.status === 'object' ? saved.status : {}
    return tasksList
      .filter(task => !deleted.includes(task.id))
      .map(task => (overrides[task.id] === 'completed' || overrides[task.id] === 'pending')
        ? { ...task, status: overrides[task.id] }
        : task)
  } catch (err) {
    // Corrupt JSON or storage unavailable (private mode): fall back to the seeds
    return tasksList
  }
}

const mockTasks = ref(loadMockTaskState())

// Persist the current mock task state as a diff against the seeds
const saveMockTaskState = () => {
  try {
    const seeds = seedMockTasks()
    const remaining = new Set(mockTasks.value.map(task => task.id))
    const state = {
      deleted: seeds.filter(seed => !remaining.has(seed.id)).map(seed => seed.id),
      status: Object.fromEntries(mockTasks.value.map(task => [task.id, task.status]))
    }
    window.localStorage.setItem(MOCK_TASKS_KEY, JSON.stringify(state))
  } catch (err) {
    // Storage unavailable or full: state simply stays in memory for this session
  }
}

// Tasks created through /api/tasks (ids start at 1000, so never collide with mock ids)
const apiTasks = ref([])

// Non-blocking notice (used by logout instead of alert())
const notice = ref('')
let noticeTimer = null

const { currentLocale, t } = useI18n()

const currentUser = computed(() => ({
  ...baseUserData,
  ...(localizedProfile[currentLocale.value] || localizedProfile.en)
}))

// Merged list shown in the Tasks modal: mock tasks (title translated) then API tasks
const tasks = computed(() => [
  ...mockTasks.value.map(task => ({
    ...task,
    title: (mockTaskTitles[task.id] || {})[currentLocale.value] || mockTaskTitles[task.id]?.en || ''
  })),
  ...apiTasks.value
])

// Definition of "open": status is not 'completed'. Used for both the profile
// badge and the count shown in the modal so they always agree.
const openTaskCount = computed(() => tasks.value.filter(task => task.status !== 'completed').length)

const loadTasks = async () => {
  try {
    apiTasks.value = await api.getTasks()
  } catch (err) {
    console.error('Failed to load tasks:', err)
  }
}

const addTask = async (taskData) => {
  try {
    // dueDate is expected as YYYY-MM-DD (value of <input type="date">)
    const newTask = await api.createTask(taskData)
    apiTasks.value.unshift(newTask)
  } catch (err) {
    console.error('Failed to add task:', err)
  }
}

const deleteTask = async (taskId) => {
  try {
    if (mockTasks.value.some(task => task.id === taskId)) {
      mockTasks.value = mockTasks.value.filter(task => task.id !== taskId)
      saveMockTaskState()
    } else {
      await api.deleteTask(taskId)
      apiTasks.value = apiTasks.value.filter(task => task.id !== taskId)
    }
  } catch (err) {
    console.error('Failed to delete task:', err)
  }
}

const toggleTask = async (taskId) => {
  try {
    const mockTask = mockTasks.value.find(task => task.id === taskId)
    if (mockTask) {
      mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
      saveMockTaskState()
    } else {
      const updatedTask = await api.toggleTask(taskId)
      const index = apiTasks.value.findIndex(task => task.id === taskId)
      if (index !== -1) {
        apiTasks.value[index] = updatedTask
      }
    }
  } catch (err) {
    console.error('Failed to toggle task:', err)
  }
}

const dismissNotice = () => {
  clearTimeout(noticeTimer)
  notice.value = ''
}

export function useAuth() {
  const isAuthenticated = ref(true)

  const logout = () => {
    // Demo app: no session to clear. Show a translated, non-blocking notice.
    notice.value = t('shell.logoutNotice')
    clearTimeout(noticeTimer)
    noticeTimer = setTimeout(() => { notice.value = '' }, 4000)
  }

  const getInitials = (name) => {
    return name
      .split(' ')
      .map(n => n[0])
      .join('')
      .toUpperCase()
  }

  return {
    currentUser,
    isAuthenticated,
    logout,
    getInitials,
    tasks,
    openTaskCount,
    loadTasks,
    addTask,
    deleteTask,
    toggleTask,
    notice,
    dismissNotice
  }
}
