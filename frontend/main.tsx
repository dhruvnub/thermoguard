import BlurText from "./react-bits/BlurText";
import AnimatedContent from "./react-bits/AnimatedContent";
import { useReducedMotion } from "motion/react";
import { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  History,
  Volume2,
  VolumeX,
  Bell,
  Database,
  Settings2,
  FileUp,
  Camera,
  Layers,
  FlaskConical,
  Menu,
  X,
} from "lucide-react";
import "@fontsource-variable/dm-sans/index.css";
import "@fontsource-variable/manrope/index.css";
import "./app.css";
import { Monitor } from "./Monitor";
import { Data, Records, Modal } from "./Pages";
import { type Store, type Frame, get } from "./model";
import Lab from "./FaultLab";
const pages = [
  { id: "monitor", name: "Monitor", title: "Thermal monitor", icon: Activity },
  { id: "dataset", name: "Dataset", title: "Dataset explorer", icon: Database },
  { id: "lab", name: "Fault lab", title: "Fault lab", icon: FlaskConical },
  { id: "alerts", name: "Alerts", title: "Alert log", icon: Bell },
  {
    id: "history",
    name: "History",
    title: "Inspection history",
    icon: History,
  },
];
const empty: Store = {
  running: false,
  error: "",
  latest: null,
  history: [],
  alerts: [],
  settings: { warning: 70, critical: 90, rise: 20, roi: "full" },
};
function App() {
  const reduceMotion = useReducedMotion();
  const [state, setState] = useState(empty),
    [frames, setFrames] = useState<Frame[]>([]),
    [page, setPage] = useState(location.hash.slice(1)),
    [modal, setModal] = useState(""),
    [offline, setOffline] = useState(false),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [sound, setSound] = useState(false),
    [menu, setMenu] = useState(false);
  const seq = useRef(0),
    audio = useRef<AudioContext | null>(null),
    alarm = useRef(0);
  const current = pages.find((x) => x.id === page) ?? pages[0];
  const count = state.alerts.filter((x) => !x.ack).length;
  function beep() {
    const a = audio.current;
    if (!a) return;
    const osc = a.createOscillator(),
      vol = a.createGain();
    osc.connect(vol);
    vol.connect(a.destination);
    vol.gain.value = 0.06;
    vol.gain.exponentialRampToValueAtTime(0.001, a.currentTime + 0.45);
    osc.frequency.value = 740;
    osc.start();
    osc.stop(a.currentTime + 0.5);
  }
  async function refresh() {
    const id = ++seq.current;
    try {
      const data: Store = await get("state");
      if (id !== seq.current) return;
      setOffline(false);
      setState(data);
      const a = data.alerts.at(-1);
      if (a && alarm.current !== a.id && !a.ack) beep();
      alarm.current = a?.id || 0;
    } catch {
      if (id === seq.current) setOffline(true);
    }
  }
  useEffect(() => {
    let active = true;
    const poll = async () => {
      if (!active) return;
      await refresh();
      setTimeout(poll, 850);
    };
    const load = async () => {
      if (!active) return;
      try {
        setFrames(await get("data"));
      } catch {
        setTimeout(load, 5000);
      }
    };
    const route = () => {
      setPage(location.hash.slice(1));
      setMenu(false);
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", route);
    poll();
    load();
    return () => {
      active = false;
      window.removeEventListener("hashchange", route);
    };
  }, []);
  async function post(path: string, init: RequestInit = {}) {
    if (busy) return;
    setMenu(false);
    setBusy(true);
    setError("");
    setModal("");
    try {
      const res = await fetch("/api/" + path, {
        method: "POST",
        ...init,
        signal: AbortSignal.timeout(120000),
      });
      if (!res.ok) {
        const detail = (await res.json().catch(() => ({}))).detail;
        throw Error(
          typeof detail === "string" ? detail : "Check the submitted values.",
        );
      }
      if (path !== "settings" && !path.startsWith("ack/"))
        location.hash = "monitor";
      await refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const settings = () => setModal("Detection settings"),
    examples = () => setModal("Examples");
  return (
    <>
      <a
        className="skip"
        href="#content"
        onClick={(e) => {
          e.preventDefault();
          document.querySelector<HTMLElement>("main")?.focus();
        }}
      >
        Skip to content
      </a>
      {menu && (
        <button
          className="backdrop"
          aria-label="Close menu"
          onClick={() => setMenu(false)}
        />
      )}
      <aside className={menu ? "open" : ""}>
        <a className="brand" href="#monitor">
          <img src="/mark.svg" alt="" />
          ThermoGuard
        </a>
        <nav>
          <small>Workspace</small>
          {pages.map((p) => (
            <a
              href={"#" + p.id}
              key={p.id}
              aria-current={p.id === current.id ? "page" : undefined}
              onClick={() => setMenu(false)}
            >
              <p.icon />
              {p.name}
              {p.id === "alerts" && count > 0 && <em>{count}</em>}
            </a>
          ))}
          {current.id !== "monitor" && <>
          <small>Sources</small>
          <button onClick={examples}>
            <Layers />
            Examples
          </button>
          <button onClick={() => setModal("Connect camera")}>
            <Camera />
            Camera
          </button>
          <button onClick={() => setModal("Import file")}>
            <FileUp />
            Import file
          </button>
          </>}
        </nav>
        <div className="bottom">
          <button
            onClick={async () => {
              if (audio.current) {
                await audio.current.close();
                audio.current = null;
                setSound(false);
              } else {
                audio.current = new AudioContext();
                await audio.current.resume();
                setSound(true);
                beep();
              }
            }}
            aria-pressed={sound}
          >
            {sound ? <Volume2 /> : <VolumeX />}Alert sound
            <i className={sound ? "on" : ""} />
          </button>
          <button onClick={settings}>
            <Settings2 />
            Settings
          </button>
          <div className="connection">
            <i className={offline ? "bad" : ""} />
            {offline ? "Disconnected" : "Local server"}
          </div>
        </div>
      </aside>
      <main tabIndex={-1} id="content">
        <div className="wrap">
          <div className="mobile">
            <button
              className="icon"
              aria-label="Open menu"
              onClick={() => setMenu(true)}
            >
              <Menu />
            </button>
            <a className="brand" href="#monitor">
              <img src="/mark.svg" alt="" />
              ThermoGuard
            </a>
            <a className="icon" href="#alerts" aria-label="Alerts">
              <Bell />
            </a>
          </div>
          <div className="heading">
            <h1 aria-label={current.title} key={current.id}>
              {reduceMotion ? current.title : <BlurText text={current.title} trigger="load"
                distance={7} blur={4} delay={45} stepDuration={0.13} />}
            </h1>
            {current.id === "dataset" && <b>{frames.length} study images</b>}
          </div>
          {current.id === "monitor" && (() => {
            const controls = <div className="quick-sources" aria-label="Analysis sources">
              <button className="dark" onClick={() => setModal("Import file")}><FileUp />Import file</button>
              <button onClick={() => setModal("Connect camera")}><Camera />Camera</button>
              <button onClick={examples}><Layers />Examples</button>
            </div>;
            return reduceMotion ? controls : <AnimatedContent trigger="mount" distance={8} duration={0.32}
              delay={0.06} initialOpacity={0.65}>{controls}</AnimatedContent>;
          })()}
          {(offline || error || state.error) && (
            <div className="error" role="alert">
              {offline
                ? "Server offline. Readings may be stale. Reconnecting…"
                : error || state.error}
              {error && (
                <button
                  className="icon"
                  aria-label="Dismiss"
                  onClick={() => setError("")}
                >
                  <X />
                </button>
              )}
            </div>
          )}
          {busy && (
            <div className="busy" role="status">
              Processing…
            </div>
          )}
          <div className="workspace-view" key={current.id}>
            {current.id === "monitor" ? (
              <Monitor
                state={state}
                frames={frames}
                post={post}
                settings={settings}
                examples={examples}
              />
            ) : current.id === "dataset" ? (
              <Data frames={frames} post={post} />
            ) : current.id === "lab" ? (
              <Lab />
            ) : (
              <Records
                state={state}
                events={current.id === "alerts"}
                post={post}
              />
            )}
          </div>
        </div>
      </main>
      {modal && (
        <Modal
          name={modal}
          close={() => {
            setMenu(false);
            setModal("");
          }}
          post={post}
          state={state}
        />
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);

