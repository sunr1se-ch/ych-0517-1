import { createRouter, createWebHashHistory } from 'vue-router'
import BatchList from '../views/BatchList.vue'
import BatchDetail from '../views/BatchDetail.vue'
import BatchCreate from '../views/BatchCreate.vue'
import EqualizationTodo from '../views/EqualizationTodo.vue'

const routes = [
  { path: '/', name: 'BatchList', component: BatchList },
  { path: '/batch/:id', name: 'BatchDetail', component: BatchDetail, props: true },
  { path: '/batch/new', name: 'BatchCreate', component: BatchCreate },
  { path: '/equalization', name: 'EqualizationTodo', component: EqualizationTodo }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

export default router
