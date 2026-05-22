<template>
  <div class="max-w-4xl mx-auto space-y-8">
    <!-- Profile Card -->
    <div class="bg-card p-8 rounded-2xl shadow-xl border border-gray-800 text-center">
      <div class="w-24 h-24 mx-auto bg-gray-800 border-4 border-accent-purple rounded-full flex items-center justify-center mb-4">
        <User class="w-12 h-12 text-accent-purple" />
      </div>
      <h2 class="text-3xl font-bold mb-2">{{ state.currentUser?.name }}</h2>
      <p class="text-gray-400 mb-6">{{ state.currentUser?.email }}</p>
      
      <div class="flex flex-wrap justify-center gap-2 mb-6">
        <span v-for="interest in state.currentUser?.interests || []" :key="interest" class="bg-accent-purple/20 text-accent-purple px-4 py-1.5 rounded-full text-sm font-medium">
          {{ interest }}
        </span>
      </div>
    </div>

    <!-- History Tabs -->
    <div class="bg-card rounded-2xl shadow-xl border border-gray-800 overflow-hidden">
      <div class="flex border-b border-gray-800 bg-gray-900/50">
        <button @click="tab='history'" :class="['flex-1 py-4 font-medium transition-colors', tab==='history' ? 'bg-card text-accent-purple border-b-2 border-accent-purple' : 'text-gray-400 hover:text-white hover:bg-gray-800/50']">Viewing History</button>
        <button @click="tab='ratings'" :class="['flex-1 py-4 font-medium transition-colors', tab==='ratings' ? 'bg-card text-accent-purple border-b-2 border-accent-purple' : 'text-gray-400 hover:text-white hover:bg-gray-800/50']">My Ratings</button>
        <button @click="tab='bookmarks'" :class="['flex-1 py-4 font-medium transition-colors', tab==='bookmarks' ? 'bg-card text-accent-purple border-b-2 border-accent-purple' : 'text-gray-400 hover:text-white hover:bg-gray-800/50']">Bookmarks</button>
      </div>

      <div class="p-6">
        <div v-if="loading" class="text-center py-8 text-gray-400">Loading...</div>

        <div v-else-if="tab==='history'" class="space-y-4">
          <div v-if="!historyData.views?.length" class="text-center text-gray-500 py-4">No viewing history yet.</div>
          <div v-for="item in historyData.views" :key="item.arxiv_id + item.viewed_at" class="flex justify-between items-center p-4 bg-primary rounded-xl">
            <div>
              <p class="font-medium text-gray-300">Paper ID: {{ item.arxiv_id }}</p>
              <p class="text-xs text-gray-500 mt-1">{{ new Date(item.viewed_at).toLocaleString() }}</p>
            </div>
            <span class="text-xs bg-gray-800 px-2 py-1 rounded">Viewed</span>
          </div>
        </div>

        <div v-else-if="tab==='ratings'" class="space-y-4">
          <div v-if="!historyData.ratings?.length" class="text-center text-gray-500 py-4">No ratings yet.</div>
          <div v-for="item in historyData.ratings" :key="item.arxiv_id + item.rated_at" class="flex justify-between items-center p-4 bg-primary rounded-xl">
            <div>
              <p class="font-medium text-gray-300">Paper ID: {{ item.arxiv_id }}</p>
              <p class="text-xs text-gray-500 mt-1">{{ new Date(item.rated_at).toLocaleString() }}</p>
            </div>
            <div class="flex text-yellow-500">
              <Star v-for="n in 5" :key="n" :class="['w-4 h-4', n <= item.score ? 'fill-current' : 'text-gray-700']" />
            </div>
          </div>
        </div>

        <div v-else-if="tab==='bookmarks'" class="space-y-4">
          <div v-if="!historyData.bookmarks?.length" class="text-center text-gray-500 py-4">No bookmarks yet.</div>
          <div v-for="item in historyData.bookmarks" :key="item.arxiv_id + item.bookmarked_at" class="flex justify-between items-center p-4 bg-primary rounded-xl">
            <div>
              <p class="font-medium text-gray-300">Paper ID: {{ item.arxiv_id }}</p>
              <p class="text-xs text-gray-500 mt-1">{{ new Date(item.bookmarked_at).toLocaleString() }}</p>
            </div>
            <Bookmark class="w-5 h-5 text-accent-purple fill-current" />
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
import { User, Star, Bookmark } from 'lucide-vue-next'

const API = 'http://localhost:8000'
const tab = ref('history')
const historyData = ref({ views: [], ratings: [], bookmarks: [] })
const loading = ref(false)

onMounted(async () => {
  if (!state.currentUser?.user_id) return
  loading.value = true
  try {
    const res = await axios.get(`${API}/users/${state.currentUser.user_id}/history`)
    historyData.value = res.data
  } catch(e) {
    console.error(e)
  } finally {
    loading.value = false
  }
})
</script>
