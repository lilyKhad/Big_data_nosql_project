<template>
  <div class="bg-card rounded-xl p-6 shadow-lg border border-gray-800">
    <div class="flex items-center justify-between mb-6">
      <h3 class="text-xl font-bold">Most Cited Papers</h3>
      <button @click="load" class="text-sm bg-gray-800 hover:bg-gray-700 px-4 py-2 rounded-lg transition-colors">Refresh</button>
    </div>

    <div v-if="loading" class="text-center py-12 text-gray-400">Loading...</div>
    
    <div v-else class="space-y-4">
      <div v-for="(paper, index) in papers" :key="paper.arxiv_id" class="flex items-center space-x-4 p-4 hover:bg-gray-800/50 rounded-xl transition-colors">
        <div class="w-10 h-10 rounded-full bg-accent-purple flex items-center justify-center font-bold shrink-0 shadow-lg shadow-accent-purple/20">
          {{ index + 1 }}
        </div>
        <div class="flex-1 min-w-0">
          <h4 class="font-semibold truncate">{{ paper.title }}</h4>
          <p class="text-sm text-gray-400 truncate">{{ paper.authors?.join(', ') }}</p>
          <div class="mt-2 h-1.5 w-full bg-gray-800 rounded-full overflow-hidden">
            <div class="h-full bg-accent-teal" :style="{ width: `${(paper.citation_count / maxCitations) * 100}%` }"></div>
          </div>
        </div>
        <div class="shrink-0 text-right">
          <div class="text-accent-teal font-bold mb-1">{{ paper.citation_count }}</div>
          <button class="text-xs bg-gray-800 hover:bg-gray-700 px-3 py-1 rounded-md transition-colors">View</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import axios from 'axios'

const API = 'http://localhost:8000'
const papers = ref([])
const loading = ref(false)

const maxCitations = computed(() => {
  if(!papers.value.length) return 1
  return Math.max(...papers.value.map(p => p.citation_count))
})

const load = async () => {
  loading.value = true
  try {
    const res = await axios.get(`${API}/papers/top?limit=20`)
    papers.value = res.data
  } catch(e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>
