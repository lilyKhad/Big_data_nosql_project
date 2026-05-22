<template>
  <div>
    <div class="flex space-x-4 mb-6 border-b border-gray-800">
      <button @click="tab='paper'" :class="['pb-3 px-4 font-medium transition-colors', tab==='paper' ? 'text-accent-purple border-b-2 border-accent-purple' : 'text-gray-400 hover:text-white']">By Paper</button>
      <button @click="tab='me'" :class="['pb-3 px-4 font-medium transition-colors', tab==='me' ? 'text-accent-purple border-b-2 border-accent-purple' : 'text-gray-400 hover:text-white']">For Me</button>
    </div>

    <!-- By Paper Tab -->
    <div v-if="tab==='paper'" class="space-y-6">
      <div class="flex space-x-4 bg-card p-4 rounded-xl border border-gray-800">
        <input v-model="arxivId" type="text" placeholder="arXiv ID (e.g. 2301.00123)" class="bg-gray-900 border border-gray-700 rounded-lg px-4 py-2 text-white flex-1 focus:outline-none focus:border-accent-purple" />
        <select v-model="method" class="bg-gray-900 border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none">
          <option value="hybrid">Hybrid</option>
          <option value="graph">Graph Only</option>
          <option value="tfidf">TF-IDF Only</option>
        </select>
        <button @click="getRecs" class="bg-accent-purple hover:bg-purple-600 px-6 py-2 rounded-lg font-medium transition-colors">Get</button>
      </div>

      <div v-if="loading" class="text-center py-8 text-gray-400">Loading...</div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div v-for="rec in results" :key="rec.arxiv_id" class="bg-card p-5 rounded-xl border border-gray-800 hover:border-accent-purple transition-colors">
          <h4 class="font-bold mb-2 line-clamp-2">{{ rec.title }}</h4>
          <p class="text-xs text-gray-400 mb-3">ID: {{ rec.arxiv_id }}</p>
          <div class="space-y-2 text-sm">
            <div class="flex justify-between items-center" v-if="rec.final_score !== undefined">
              <span class="text-gray-400">Final Score</span>
              <span class="text-accent-purple font-bold">{{ rec.final_score.toFixed(3) }}</span>
            </div>
            <div class="h-1.5 w-full bg-gray-800 rounded-full overflow-hidden" v-if="rec.final_score !== undefined">
              <div class="h-full bg-accent-purple" :style="{ width: `${rec.final_score*100}%` }"></div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- For Me Tab -->
    <div v-if="tab==='me'" class="space-y-6">
      <button @click="getMyRecs" class="bg-accent-teal hover:bg-teal-500 text-gray-900 px-6 py-3 rounded-xl font-bold transition-colors shadow-lg shadow-accent-teal/20">Load My Recommendations</button>
      
      <div v-if="loadingMe" class="text-center py-8 text-gray-400">Loading...</div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div v-for="rec in myResults" :key="rec.arxiv_id" class="bg-card p-5 rounded-xl border border-gray-800 hover:border-accent-teal transition-colors">
          <h4 class="font-bold mb-2 line-clamp-2">{{ rec.title }}</h4>
          <div class="flex justify-between items-center mt-4 pt-4 border-t border-gray-800">
            <span class="text-accent-teal font-medium text-sm">Score: {{ rec.final_score?.toFixed(3) }}</span>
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

const API = 'http://localhost:8000'
const tab = ref('paper')

const arxivId = ref('')
const method = ref('hybrid')
const results = ref([])
const loading = ref(false)

const getRecs = async () => {
  if(!arxivId.value) return
  loading.value = true
  try {
    const res = await axios.get(`${API}/recommend/${arxivId.value}?method=${method.value}&top_n=10`)
    results.value = res.data
  } catch(e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const myResults = ref([])
const loadingMe = ref(false)

const getMyRecs = async () => {
  loadingMe.value = true
  try {
    const res = await axios.get(`${API}/recommend/user/${state.currentUser.user_id}?top_n=10`)
    myResults.value = res.data
  } catch(e) {
    console.error(e)
  } finally {
    loadingMe.value = false
  }
}
</script>
