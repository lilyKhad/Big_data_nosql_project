<template>
  <div>
    <!-- Stat Cards -->
    <div class="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
      <div class="bg-card p-6 rounded-xl border-l-4 border-accent-purple shadow-lg hover:-translate-y-1 transition-transform">
        <div class="flex items-center space-x-4">
          <div class="p-3 bg-primary rounded-lg text-accent-purple"><FileText class="w-6 h-6" /></div>
          <div>
            <p class="text-gray-400 text-sm">Total Papers</p>
            <p class="text-2xl font-bold">{{ topPapers.length > 0 ? '100+' : '-' }}</p>
          </div>
        </div>
      </div>
      <div class="bg-card p-6 rounded-xl border-l-4 border-accent-purple shadow-lg hover:-translate-y-1 transition-transform">
        <div class="flex items-center space-x-4">
          <div class="p-3 bg-primary rounded-lg text-accent-purple"><Users class="w-6 h-6" /></div>
          <div>
            <p class="text-gray-400 text-sm">Communities</p>
            <p class="text-2xl font-bold">{{ commStats?.total_communities || '-' }}</p>
          </div>
        </div>
      </div>
      <div class="bg-card p-6 rounded-xl border-l-4 border-accent-purple shadow-lg hover:-translate-y-1 transition-transform">
        <div class="flex items-center space-x-4">
          <div class="p-3 bg-primary rounded-lg text-accent-purple"><Trophy class="w-6 h-6" /></div>
          <div>
            <p class="text-gray-400 text-sm">Most Cited</p>
            <p class="text-lg font-bold line-clamp-1" :title="topPapers[0]?.title">{{ topPapers[0]?.title || '-' }}</p>
          </div>
        </div>
      </div>
      <div class="bg-card p-6 rounded-xl border-l-4 border-accent-purple shadow-lg hover:-translate-y-1 transition-transform">
        <div class="flex items-center space-x-4">
          <div class="p-3 bg-primary rounded-lg text-accent-purple"><User class="w-6 h-6" /></div>
          <div>
            <p class="text-gray-400 text-sm">Active User</p>
            <p class="text-xl font-bold line-clamp-1">{{ state.currentUser?.name }}</p>
          </div>
        </div>
      </div>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-8">
      <!-- Top 5 Papers -->
      <div class="bg-card rounded-xl shadow-lg border border-gray-800 p-6">
        <h3 class="text-xl font-semibold mb-4 border-b border-gray-800 pb-2">Top 5 Papers</h3>
        <div class="space-y-4">
          <div v-for="paper in topPapers.slice(0,5)" :key="paper.arxiv_id" class="p-4 bg-primary rounded-lg hover:ring-1 ring-accent-purple transition-all">
            <h4 class="font-bold line-clamp-2">{{ paper.title }}</h4>
            <p class="text-sm text-gray-400 mt-1">{{ paper.authors?.slice(0,3).join(', ') }} <span v-if="paper.authors?.length > 3">et al.</span></p>
            <div class="mt-2 flex items-center justify-between">
              <span class="text-xs bg-accent-purple/20 text-accent-purple px-2 py-1 rounded-full">{{ paper.citation_count }} citations</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Community Overview -->
      <div class="bg-card rounded-xl shadow-lg border border-gray-800 p-6">
        <h3 class="text-xl font-semibold mb-4 border-b border-gray-800 pb-2">Community Overview</h3>
        <div v-if="commStats" class="space-y-4">
          <div class="flex justify-between text-sm text-gray-400 mb-2">
            <span>Largest</span>
            <span>Avg Size: {{ commStats.average_size }}</span>
          </div>
          <div v-for="comm in commStats.top_5" :key="comm.community_id" class="mb-3">
            <div class="flex justify-between text-sm mb-1">
              <span>Community {{ comm.community_id }}</span>
              <span>{{ comm.size }} members</span>
            </div>
            <div class="h-2 w-full bg-gray-800 rounded-full overflow-hidden">
              <div class="h-full bg-accent-teal" :style="{ width: `${(comm.size / commStats.largest)*100}%` }"></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import { state } from '../main.js'
import { FileText, Users, Trophy, User } from 'lucide-vue-next'

const API = 'http://localhost:8000'
const topPapers = ref([])
const commStats = ref(null)

onMounted(async () => {
  try {
    const res1 = await axios.get(`${API}/papers/top?limit=10`)
    topPapers.value = res1.data

    const res2 = await axios.get(`${API}/communities/stats`)
    commStats.value = res2.data
  } catch(e) {
    console.error(e)
  }
})
</script>
