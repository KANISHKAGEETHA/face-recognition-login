export const THRESHOLD = 0.6;
export const HIGH_THRESHOLD = 0.45;
export function validDescriptor(value) {
  return Array.isArray(value) && value.length === 128 &&
    value.every(number => typeof number === "number" && Number.isFinite(number));
}
export function compare(stored, live) {
  if (!validDescriptor(stored) || !validDescriptor(live)) throw new Error("Invalid face descriptor.");
  const distance = Math.sqrt(stored.reduce((sum, value, index) => sum + (value - live[index]) ** 2, 0));
  return { distance, matched: distance <= THRESHOLD,
    confidence: distance <= HIGH_THRESHOLD ? "High" : distance <= THRESHOLD ? "Medium" : "Low" };
}
export function usernameKey(name) {
  if (!/^[a-zA-Z0-9_.-]{3,32}$/.test(name.trim())) throw new Error("Use 3–32 letters, numbers, dots, underscores or hyphens.");
  return "facekey.profile.v1." + name.trim().toLowerCase();
}
