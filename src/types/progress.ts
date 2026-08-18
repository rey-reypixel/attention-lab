/** One logged learner interaction, scored by the copilot. */
export interface ProgressEntry {
  topic: string;
  prompt?: string;
  mastery_score: number;
  confusion_score: number;
}

export interface CopilotReply {
  message: string;
}
