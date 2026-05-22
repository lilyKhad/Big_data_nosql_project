<template>
  <div>
    <div class="flex space-x-4 mb-8">
      <div class="relative flex-1">
        <SearchIcon class="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400 w-5 h-5" />
        <input v-model="query" @keyup.enter="search" type="text" class="w-full bg-card border border-gray-800 rounded-xl py-3 pl-12 pr-4 text-white focus:outline-none focus:border-accent-purple" placeholder="Search papers by title..." />
      </div>
      <button @click="search" class="bg-accent-purple hover:bg-purple-600 px-6 py-3 rounded-xl font-medium transition-colors">Search</button>
    </div>

    <div v-if="loading" class="text-center py-12">
      <Loader2 class="w-8 h-8 animate-spin mx-auto text-accent-purple" />
    </div>

    <div v-else class="grid grid-cols-1 md:grid-cols-2 gap-6">
      <div v-for="paper in results" :key="paper.arxiv_id" class="bg-card p-6 rounded-xl border border-gray-800 shadow-md hover:border-accent-purple transition-colors">
        <h3 class="text-lg font-bold line-clamp-2 mb-2">{{ paper.title }}</h3>
        <p class="text-gray-400 text-sm mb-4">{{ paper.authors?.slice(0,3).join(', ') }} <span v-if="paper.authors?.length > 3">et al.</span></p>
        
        <div class="flex flex-wrap gap-2 mb-4">
          <span v-for="cat in paper.categories?.slice(0,3)" :key="cat" class="text-xs bg-gray-800 text-gray-300 px-2 py-1 rounded-md">{{ cat }}</span>
        </div>

        <div class="flex items-center justify-between mt-4 pt-4 border-t border-gray-800">
          <span class="text-sm text-accent-teal font-medium">{{ paper.citation_count }} Citations</span>
          <div class="flex space-x-2">
            <button @click="bookmark(paper.arxiv_id)" class="px-3 py-1 bg-gray-800 hover:bg-gray-700 rounded-md text-sm transition-colors">Bookmark</button>
            <button @click="viewDetails(paper.arxiv_id)" class="px-3 py-1 bg-accent-purple hover:bg-purple-600 rounded-md text-sm transition-colors">View</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import axios from 'axios'
import { state } from '../main.js'
import { Search as SearchIcon, Loader2 } from 'lucide-vue-next'

const API = 'http://localhost:8000'
const query = ref('')
const results = ref([])
const loading = ref(false)

const search = async () => {
  if(!query.value) return
  loading.value = true
  try {
    const res = await axios.get(`${API}/papers/search?query=${encodeURIComponent(query.value)}&limit=20`)
    results.value = res.data
  } catch(e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const bookmark = async (id) => {
  try {
    await axios.post(`${API}/users/${state.currentUser.user_id}/bookmark/${id}`)
    alert('Bookmarked!')
  } catch(e) {
    console.error(e)
  }
}

const viewDetails = async (id) => {
  // Normally opens a modal, for simplicity we log the view
  try {
    await axios.post(`${API}/users/${state.currentUser.user_id}/view/${id}`)
    alert('Viewed paper details!')
  } catch(e) {
    console.error(e)
  }
}
</script>
