export type Limits = {
  warning: number;
  critical: number;
  rise: number;
  roi: string;
};
export type Frame = {
  id: string;
  group: string;
  peak: number;
  mean: number;
  min: number;
  zone: string;
  contrast: number;
  spot: number | null;
};
export type Reading = {
  id: number;
  file_id?: string|null;
  session: number;
  source: string;
  peak: number | null;
  mean: number | null;
  min: number | null;
  zone: string;
  contrast: number;
  confidence: number | null;
  diagnosis: string;
  image: string;
  status: string;
  time: string;
  ack: boolean;
  limits: Limits;
};
export type Store = {
  settings: Limits;
  running: boolean;
  error: string;
  latest: Reading | null;
  history: Reading[];
  alerts: Reading[];
};
export type Session = {
  id: number;
  source: string;
  started: string;
  ended: string | null;
  frames: number;
  alerts: number;
  peak: number | null;
};
export type Post = (path: string, init?: RequestInit) => void;
export const groups: Record<string, string> = {
  CML: "Corroded · Medium load",
  HML: "Healthy · Medium load",
  CNL: "Corroded · No load",
  HNL: "Healthy · No load",
  CFL: "Corroded · Full load",
  HFL: "Healthy · Full load",
};
export const fmt = (n: number | null | undefined) =>
  n == null ? "—" : n.toFixed(2) + " °C";
export const stamp = (time: string) =>
  new Date(time).toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
export const get = async (path: string) => {
  const r = await fetch("/api/" + path, {
    cache: "no-store",
    signal: AbortSignal.timeout(9000),
  });
  if (!r.ok) throw Error(path + " unavailable");
  return r.json();
};
