export { AnswerForm } from "@/features/investigation/components/AnswerForm";
export { HintPanel } from "@/features/investigation/components/HintPanel";
export { QuestionPanel } from "@/features/investigation/components/QuestionPanel";
export { SubmissionResult } from "@/features/investigation/components/SubmissionResult";
export { useQuestionSelection } from "@/features/investigation/hooks/useQuestionSelection";
export type { QuestionSelection } from "@/features/investigation/hooks/useQuestionSelection";
export {
  getHints,
  getQuestions,
  submitAnswer,
} from "@/features/investigation/services/questionService";
