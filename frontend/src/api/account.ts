import api from './client'
import type { User } from './auth'

export const accountApi = {
  async getProfile() {
    return (await api.get<User>('/account/profile')).data
  },
  async updateProfile(full_name: string) {
    return (await api.patch<User>('/account/profile', { full_name })).data
  },
  async changePassword(current_password: string, new_password: string) {
    return (await api.post('/account/change-password', { current_password, new_password })).data
  },
  async logoutAll(password: string) {
    return (await api.post('/account/logout-all', { password })).data
  },
}
