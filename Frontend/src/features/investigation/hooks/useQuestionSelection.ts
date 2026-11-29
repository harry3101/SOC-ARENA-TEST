import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";

import type { Question } from "@/types/api";

export interface QuestionSelection {
  activeQuestion: Question | null;
  activeIndex: number;
  selectQuestion: (questionId: string) => void;
}

/**
 * Keeps the selected investigation question in sync with the `?question=`
 * search param while defaulting to the first unanswered question.
 */
export function useQuestionSelection(questions: Question[]): QuestionSelection {
  const [searchParams, setSearchParams] = useSearchParams();
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const activeQuestionId = searchParams.get("question");

  useEffect(() => {
    if (selectedId || activeQuestionId || questions.length === 0) return;
    const firstOpen = questions.find((question) => !question.completed);
    setSelectedId((firstOpen ?? questions[0]).id);
  }, [activeQuestionId, questions, selectedId]);

  const activeIndex = useMemo(() => {
    if (questions.length === 0) return -1;
    const preferredId = activeQuestionId ?? selectedId;
    if (preferredId) {
      const found = questions.findIndex((question) => question.id === preferredId);
      if (found >= 0) return found;
    }
    const firstOpen = questions.findIndex((question) => !question.completed);
    return firstOpen >= 0 ? firstOpen : 0;
  }, [activeQuestionId, questions, selectedId]);

  function selectQuestion(questionId: string) {
    setSelectedId(questionId);
    setSearchParams({ question: questionId });
  }

  return {
    activeQuestion: activeIndex >= 0 ? questions[activeIndex] : null,
    activeIndex,
    selectQuestion,
  };
}
