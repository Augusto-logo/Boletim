import { api } from '@api/client'
import { errorMessage } from '@utils/errors'

export type Profile = { display_name: string; whatsapp_number: string }

export async function getProfile(): Promise<Profile> {
  try {
    const { data } = await api.get<Profile>('/auth/profile')
    return data
  } catch (error) {
    throw new Error(errorMessage(error, 'Não foi possível carregar o perfil.'))
  }
}

export async function updateProfile(profile: Profile): Promise<Profile> {
  try {
    const { data } = await api.put<Profile>('/auth/profile', profile)
    return data
  } catch (error) {
    throw new Error(errorMessage(error, 'Não foi possível salvar o perfil.'))
  }
}
