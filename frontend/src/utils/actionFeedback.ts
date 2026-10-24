export interface ActionFeedback { tone: "success" | "error"; message: string; }
interface ClipboardWriter { writeText(value: string): Promise<void>; }

export async function copyTextWithFeedback(value: string, successMessage: string, failureMessage: string, clipboard: ClipboardWriter = navigator.clipboard): Promise<ActionFeedback> {
  try {
    await clipboard.writeText(value);
    return { tone: "success", message: successMessage };
  } catch {
    return { tone: "error", message: failureMessage };
  }
}
