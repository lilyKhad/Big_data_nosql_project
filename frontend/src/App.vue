<template>
  <div v-if="$route.name === 'Login'" class="min-h-screen bg-primary">
    <router-view />
  </div>
  <div v-else class="flex min-h-screen bg-primary text-white">
    <!-- Sidebar -->
    <aside class="w-64 bg-secondary flex-shrink-0 flex flex-col shadow-lg border-r border-gray-800">
      <div class="p-6 border-b border-gray-800">
        <h1 class="text-xl font-bold flex items-center text-accent-purple">
          <Layers class="mr-2" /> PaperGraph
        </h1>
      </div>
      <nav class="flex-1 p-4 space-y-2">
        <router-link to="/dashboard" class="nav-link"><LayoutDashboard class="w-5 mr-3" /> Dashboard</router-link>
        <router-link to="/search" class="nav-link"><Search class="w-5 mr-3" /> Search Papers</router-link>
        <router-link to="/top-papers" class="nav-link"><Trophy class="w-5 mr-3" /> Top Papers</router-link>
        <router-link to="/recommendations" class="nav-link"><Lightbulb class="w-5 mr-3" /> Recommendations</router-link>
        <router-link to="/communities" class="nav-link"><Users class="w-5 mr-3" /> Communities</router-link>
        <router-link to="/profile" class="nav-link"><User class="w-5 mr-3" /> My Profile</router-link>
      </nav>
    </aside>

    <!-- Main Content -->
    <main class="flex-1 flex flex-col max-h-screen overflow-hidden">
      <!-- Topbar -->
      <header class="h-16 bg-secondary flex items-center justify-between px-8 border-b border-gray-800 shrink-0 shadow-md">
        <h2 class="text-xl font-semibold">{{ $route.name }}</h2>
        <div class="flex items-center space-x-4">
          <span class="text-gray-300 font-medium">👋 {{ state.currentUser?.name || 'Guest' }}</span>
          <button @click="logout" class="bg-gray-800 hover:bg-gray-700 px-4 py-2 rounded-lg text-sm transition-colors text-white border border-gray-700">Logout</button>
        </div>
      </header>

      <!-- Page Content -->
      <div class="flex-1 overflow-y-auto p-8 bg-primary">
        <router-view />
      </div>
    </main>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { state } from './main.js'
import { LayoutDashboard, Search, Trophy, Lightbulb, Users, User, Layers } from 'lucide-vue-next'

const router = useRouter()

const logout = () => {
  localStorage.removeItem('user')
  state.currentUser = null
  router.push('/login')
}
</script>

<style>
@reference "./style.css";
.nav-link {
  @apply flex items-center px-4 py-3 text-gray-400 hover:text-white hover:bg-gray-800 rounded-lg transition-colors font-medium;
}
.router-link-active {
  @apply bg-accent-purple text-white shadow-lg shadow-accent-purple/20;
}
.router-link-active:hover {
  @apply bg-accent-purple text-white;
}
</style>
