<template>
  <div class="flex items-center justify-center min-h-screen">
    <div class="bg-secondary rounded-2xl shadow-2xl p-8 w-full max-w-md border border-gray-800">
      <div class="text-center mb-8">
        <Layers class="w-16 h-16 mx-auto text-accent-purple mb-4" />
        <h2 class="text-3xl font-bold">PaperGraph</h2>
        <p class="text-gray-400 mt-2">Scientific Papers Explorer</p>
      </div>

      <div class="flex mb-6 bg-gray-900 rounded-lg p-1">
        <button @click="mode = 'login'" :class="['flex-1 py-2 rounded-md font-medium transition-colors', mode === 'login' ? 'bg-accent-purple text-white shadow' : 'text-gray-400 hover:text-white']">Login</button>
        <button @click="mode = 'register'" :class="['flex-1 py-2 rounded-md font-medium transition-colors', mode === 'register' ? 'bg-accent-purple text-white shadow' : 'text-gray-400 hover:text-white']">Register</button>
      </div>

      <!-- Login Form -->
      <form v-if="mode === 'login'" @submit.prevent="handleLogin" class="space-y-4">
        <div>
          <label class="block text-sm font-medium text-gray-400 mb-1">Email</label>
          <input v-model="loginForm.email" type="email" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-accent-purple focus:ring-1 focus:ring-accent-purple transition-colors" placeholder="john@example.com" required />
        </div>
        <div>
          <label class="block text-sm font-medium text-gray-400 mb-1">Password</label>
          <input v-model="loginForm.password" type="password" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-accent-purple focus:ring-1 focus:ring-accent-purple transition-colors" placeholder="••••••••" required />
        </div>
        <button type="submit" class="w-full bg-accent-purple hover:bg-purple-600 text-white font-semibold py-3 rounded-lg transition-colors mt-4">Sign In</button>
      </form>

      <!-- Register Form -->
      <form v-else @submit.prevent="handleRegister" class="space-y-4">
        <div>
          <label class="block text-sm font-medium text-gray-400 mb-1">Name</label>
          <input v-model="registerForm.name" type="text" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-accent-purple" required />
        </div>
        <div>
          <label class="block text-sm font-medium text-gray-400 mb-1">Email</label>
          <input v-model="registerForm.email" type="email" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-accent-purple" required />
        </div>
        <div>
          <label class="block text-sm font-medium text-gray-400 mb-1">Password</label>
          <input v-model="registerForm.password" type="password" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-accent-purple" required />
        </div>
        <div>
          <label class="block text-sm font-medium text-gray-400 mb-1">Interests (comma separated)</label>
          <input v-model="registerForm.interests" type="text" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-accent-purple" placeholder="NLP, graph neural networks" />
        </div>
        <button type="submit" class="w-full bg-accent-purple hover:bg-purple-600 text-white font-semibold py-3 rounded-lg transition-colors mt-4">Create Account</button>
      </form>

      <div v-if="errorMsg" class="mt-4 p-3 bg-danger/20 border border-danger text-danger rounded-lg text-sm text-center">
        {{ errorMsg }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { state } from '../main.js'
import axios from 'axios'
import { Layers } from 'lucide-vue-next'

const router = useRouter()
const API = 'http://localhost:8000'

const mode = ref('login')
const errorMsg = ref('')

const loginForm = reactive({ email: '', password: '' })
const registerForm = reactive({ name: '', email: '', password: '', interests: '' })

const handleLogin = async () => {
  try {
    errorMsg.value = ''
    const res = await axios.post(`${API}/users/login`, loginForm)
    if(res.data.user_id) {
      localStorage.setItem('user', JSON.stringify(res.data.user))
      state.currentUser = res.data.user
      router.push('/dashboard')
    }
  } catch(e) {
    errorMsg.value = e.response?.data?.detail || e.message
  }
}

const handleRegister = async () => {
  try {
    errorMsg.value = ''
    const payload = {
      ...registerForm,
      interests: registerForm.interests.split(',').map(s=>s.trim()).filter(s=>s)
    }
    const res = await axios.post(`${API}/users/register`, payload)
    if(res.data.user_id) {
      localStorage.setItem('user', JSON.stringify(res.data.user))
      state.currentUser = res.data.user
      router.push('/dashboard')
    }
  } catch(e) {
    errorMsg.value = e.response?.data?.detail || e.message
  }
}
</script>
