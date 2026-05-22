<template>
  <div>
    <!-- Community Stats -->
    <div v-if="stats" class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
      <div class="bg-card p-6 rounded-xl border-t-4 border-accent-purple shadow-lg">
        <p class="text-gray-400 text-sm">Total Communities</p>
        <p class="text-3xl font-bold mt-2">{{ stats.total_communities }}</p>
      </div>
      <div class="bg-card p-6 rounded-xl border-t-4 border-accent-teal shadow-lg">
        <p class="text-gray-400 text-sm">Largest Community</p>
        <p class="text-3xl font-bold mt-2">{{ stats.largest }} <span class="text-sm font-normal text-gray-400">members</span></p>
      </div>
      <div class="bg-card p-6 rounded-xl border-t-4 border-gray-500 shadow-lg">
        <p class="text-gray-400 text-sm">Average Size</p>
        <p class="text-3xl font-bold mt-2">{{ stats.average_size }}</p>
      </div>
    </div>

    <!-- Community Grid -->
    <div v-if="loading" class="text-center py-12 text-gray-400">Loading communities...</div>
    
    <div v-else class="grid grid-cols-1 md:grid-cols-3 gap-6">
      <div v-for="comm in communities" :key="comm.community_id" class="bg-card p-6 rounded-xl border border-gray-800 shadow-md">
        <div class="flex justify-between items-start mb-4">
          <div class="w-12 h-12 rounded-full bg-accent-purple flex items-center justify-center font-bold text-lg shadow-lg">
            {{ comm.community_id }}
          </div>
          <span class="bg-gray-800 px-3 py-1 rounded-full text-sm">{{ comm.size }} members</span>
        </div>
        
        <h4 class="font-semibold text-gray-300 mb-2">Key Members</h4>
        <div class="flex flex-wrap gap-2 mb-4">
          <span v-for="member in comm.members.slice(0,5)" :key="member" class="text-xs bg-gray-900 border border-gray-700 px-2 py-1 rounded-md">{{ member }}</span>
          <span v-if="comm.members.length > 5" class="text-xs text-gray-500 py-1">+{{ comm.members.length - 5 }} more</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const API = 'http://localhost:8000'
const stats = ref(null)
const communities = ref([])
const loading = ref(false)

onMounted(async () => {
  loading.value = true
  try {
    const res1 = await axios.get(`${API}/communities/stats`)
    stats.value = res1.data

    const res2 = await axios.get(`${API}/communities`)
    communities.value = res2.data
  } catch(e) {
    console.error(e)
  } finally {
    loading.value = false
  }
})
</script>
