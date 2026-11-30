import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getBranches, getCommitDetail, getCommits } from '../api/commits.js'
import { getProject } from '../api/projects.js'
import { latestRequests } from '../utils/latest.js'

export const useCommitsStore = defineStore('commits', () => {
  const selectedProject = ref(null)
  const selectedBranch = ref('HEAD')
  const branches = ref(null)
  const commits = ref(null)
  const currentCommit = ref(null)
  const selectedBaseCommit = ref(null)
  const selectedTargetCommit = ref(null)
  const requests = latestRequests()

  function open(id) {
    for (const key of ['project', 'branches', 'commits', 'detail']) requests.cancel(key)
    selectedProject.value = null
    selectedBranch.value = 'HEAD'
    branches.value = commits.value = currentCommit.value = null
    selectedBaseCommit.value = selectedTargetCommit.value = null
    if (!id) return
    return requests.run('project', (options) => getProject(id, options),
      (project) => { selectedProject.value = project })
  }

  function loadBranches(id) {
    return requests.run('branches', (options) => getBranches(id, options),
      (value) => { branches.value = value })
  }

  function loadCommits(id, params) {
    commits.value = null
    return requests.run('commits', (options) => getCommits(id, params, options),
      (value) => { commits.value = value })
  }

  function loadDetail(id, sha) {
    currentCommit.value = null
    return requests.run('detail', (options) => getCommitDetail(id, sha, options),
      (value) => { currentCommit.value = value })
  }

  return { selectedProject, selectedBranch, branches, commits, currentCommit, selectedBaseCommit,
    selectedTargetCommit, loading: requests.loading, errors: requests.errors,
    open, loadBranches, loadCommits, loadDetail }
})
