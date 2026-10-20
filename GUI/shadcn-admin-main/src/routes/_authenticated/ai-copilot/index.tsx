import { createFileRoute } from '@tanstack/react-router'
import { AiCopilot } from '@/features/ai-copilot'

export const Route = createFileRoute('/_authenticated/ai-copilot/')({
  component: AiCopilot,
})
