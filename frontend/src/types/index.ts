import { z } from 'zod'

export const RepositorySchema = z.object({
  id: z.string(),
  name: z.string(),
  url: z.string().url(),
  description: z.string().optional(),
})

export const IssueSchema = z.object({
  id: z.string(),
  title: z.string(),
  description: z.string().optional(),
  status: z.enum(['open', 'closed']),
  url: z.string().url(),
})

export const UserSchema = z.object({
  id: z.string(),
  name: z.string(),
  email: z.string().email(),
  avatar: z.string().url().optional(),
})

export type Repository = z.infer<typeof RepositorySchema>
export type Issue = z.infer<typeof IssueSchema>
export type User = z.infer<typeof UserSchema>
