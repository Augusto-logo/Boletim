import type { ApiUser, User } from '@/auth/types'
import { errorMessage, UserFacingError } from '@utils/errors'

export async function withErrorMessage<T>(
  request: () => Promise<T>,
  fallback: string,
): Promise<T> {
  try {
    return await request()
  } catch (error) {
    throw new UserFacingError(errorMessage(error, fallback), { cause: error })
  }
}

export function mapApiUserToUser(user: ApiUser): User {
  return {
    ...user,
    display_name: user.name || user.username,
    must_change_password: user.must_change_password,
    is_active: !user.is_deleted,
    phone_number: user.phone_number,
    is_super_user: user.is_super_user,
  }
}
