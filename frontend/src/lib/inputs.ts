// Kirish fayli yuklash — ChatPanel va TaskComposer uchun bitta yo'l.
// Server tomonda `inputs_store.py` kengaytma allowlist, 512 MB limit va
// nom tozalashni tekshiradi; bu yerdagi `accept` faqat fayl tanlash maslahati.

export interface UploadedInput {
  name: string;
  path: string;
  size: number;
}

export const INPUT_ACCEPT = 'video/*,audio/*,image/*,.glb,.gltf,.obj,.fbx';

export async function uploadInput(file: File): Promise<UploadedInput> {
  const body = new FormData();
  body.append('file', file);
  const response = await fetch('/api/inputs', { method: 'POST', body });
  const data = (await response.json().catch(() => ({}))) as {
    detail?: string;
    name?: string;
    path?: string;
    size?: number;
  };
  if (!response.ok || !data.path) {
    throw new Error(data.detail || `Yuklash xatosi (${response.status})`);
  }
  return { name: data.name || file.name, path: data.path, size: data.size ?? file.size };
}

export function buildPromptWithInput(prompt: string, path: string | null | undefined): string {
  const clean = (path || '').trim();
  if (!clean) return prompt;
  return `${prompt}\n\nKirish fayli: ${clean}`;
}

export function defaultClipPrompt(name: string): string {
  return `Yuklangan klipdan qisqa montaj qil: ${name}`;
}
