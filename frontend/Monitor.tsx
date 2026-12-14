import { useState, useRef } from "react";
import {
  Play,
  Maximize,
  Square,
  ChevronLeft,
  ChevronRight,
  Flame,
  ScanLine,
  Activity,
  ArrowUpRight,
  FileDown,
  SlidersHorizontal,
  Focus,
  ChartNoAxesCombined,
  ScanEye,
  TriangleAlert,
} from "lucide-react";
import { type Store, type Post, type Frame, groups, fmt, stamp } from "./model";

type Point = {
  peak: number | null;
  mean: number | null;
  contrast: number;
  id: string | number;
};
function Trend({
  points,
  visual,
  active,
  onPick,
}: {
  points: Point[];
  visual: boolean;
  active: string;
  onPick?: (i: number) => void;
}) {
  const [hover, setHover] = useState<number | null>(null);
  const [range, setRange] = useState(100);
  const data = points.slice(-range),
    vals = data.flatMap((p) => (visual ? [p.contrast] : [p.mean!, p.peak!]));
  const lo = Math.floor(Math.min(...vals) / 10) * 10,
    hi = Math.ceil(Math.max(...vals) / 10) * 10 + 5;
  const x = (i: number) =>
    data.length === 1 ? 50 : (100 * i) / (data.length - 1);
  const y = (v: number) => (100 * (hi - v)) / (hi - lo);
  const idx = hover ?? data.findIndex((p) => p.id === active),
    sample = data[idx];
  const line = (key: keyof Pick<Point, "peak" | "mean" | "contrast">) =>
    data.map((p, i) => (i ? "L" : "M") + x(i) + " " + y(p[key]!)).join(" ");
  const primary = visual ? "contrast" : "peak";
  return (
    <section className="card trend">
      <header>
        <h2>
          <ChartNoAxesCombined />
          {visual ? "Visual contrast" : "Temperature profile"}
        </h2>
        <div className="row">
          <span className="legend">{visual ? "Contrast" : "Peak"}</span>
          {!visual && <span className="legend alt">Average</span>}
          <select
            aria-label="Chart range"
            value={range}
            onChange={(e) => setRange(+e.target.value)}
          >
            <option value="100">All displayed</option>
            <option value="30">Last 30</option>
            <option value="10">Last 10</option>
          </select>
        </div>
      </header>
      {data.length === 0 ? (
        <p>Waiting for the first reading…</p>
      ) : (
        <div
          className="plot"
          style={{ cursor: onPick ? "pointer" : "crosshair" }}
          onMouseMove={(e) => {
            const rect = e.currentTarget.getBoundingClientRect();
            setHover(
              Math.round(
                (data.length - 1) *
                  Math.max(
                    0,
                    Math.min(1, (e.clientX - rect.left) / rect.width),
                  ),
              ),
            );
          }}
          onMouseLeave={() => setHover(null)}
          onClick={() => sample && onPick?.(points.length - data.length + idx)}
        >
          {[0, 1, 2, 3, 4].map((i) => (
            <div key={i} className="gridline" style={{ top: i * 25 + "%" }}>
              <span>
                {Math.round(hi - ((hi - lo) * i) / 4)}
                {visual ? " pp" : "°"}
              </span>
            </div>
          ))}
          <svg
            preserveAspectRatio="none"
            viewBox="0 0 100 100"
            aria-label="Readings in frame order"
          >
            <defs>
              <linearGradient id="fill" x2="0" y2="1">
                <stop stopColor="#ff7850" stopOpacity=".2" />
                <stop offset="1" stopColor="#ff8b59" stopOpacity=".015" />
              </linearGradient>
            </defs>
            <path d={line(primary) + " L100 100 L0 100 Z"} fill="url(#fill)" />
            <path
              d={line(primary)}
              stroke="#fb7146"
              fill="none"
              strokeWidth="2.4"
              vectorEffect="non-scaling-stroke"
              strokeLinejoin="round"
            />
            {!visual && (
              <path
                d={line("mean")}
                stroke="#8670df"
                fill="none"
                strokeWidth="2.4"
                vectorEffect="non-scaling-stroke"
                strokeLinejoin="round"
              />
            )}
          </svg>
          {sample && (
            <>
              <div className="cursor" style={{ left: x(idx) + "%" }}>
                <em style={{ top: y(sample[primary]!) + "%" }} />
              </div>
              {hover != null && (
                <div
                  className="tooltip"
                  style={{ left: Math.max(7, Math.min(x(idx), 93)) + "%" }}
                >
                  {sample.id} ·{" "}
                  {visual ? sample.contrast + " pp" : fmt(sample.peak)}
                </div>
              )}
            </>
          )}
          {data.length === 1 ? (
            <b className="single">
              {visual ? data[0].contrast + " pp" : fmt(data[0].peak)} · 1 frame
            </b>
          ) : (
            <div className="ticks">
              {[0, 0.25, 0.5, 0.75, 1].map((t) => (
                <span key={t}>
                  {data[Math.round(t * (data.length - 1))].id}
                </span>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
export function Monitor({
  state,
  frames,
  post,
  settings,
  examples,
}: {
  state: Store;
  frames: Frame[];
  post: Post;
  settings: () => void;
  examples: () => void;
}) {
  const [id, setId] = useState("FLIR0510"),
    [palette, setPalette] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const [previewAt, setPreviewAt] = useState<number | null>(null);
  const r =
      state.latest?.id === previewAt && !state.running ? null : state.latest,
    f = frames.find((x) => x.id === id) ?? frames[0],
    group = frames.filter((x) => x.group === f?.group),
    i = group.indexOf(f);
  const preview = !r && !state.running;
  const a = r ?? (preview ? f : null);
  const visual = !!r && r.peak == null;
  const readings: Store["history"] = [];
  if (r) {
    for (const x of [...state.history].reverse()) {
      if (x.session !== r.session || x.source !== r.source ||
          JSON.stringify(x.limits) !== JSON.stringify(r.limits) ||
          (x.peak == null) !== visual) break;
      readings.unshift(x);
    }
  }
  const sensor = r?.source === "Sensor · Celsius";
  const last = readings.at(-1);
  let first = last;
  for (let j=readings.length-2; j>=0 && sensor && last && first; --j) {
    const t=Date.parse(readings[j].time);
    if (Date.parse(first.time)-t>5000 || Date.parse(last.time)-t>30000) break;
    first=readings[j];
  }
  const elapsed = last && first ? (Date.parse(last.time)-Date.parse(first.time))/1000 : 0;
  const rate = elapsed>=5 && first?.peak!=null && last?.peak!=null
    ? (last.peak-first.peak)*60/elapsed : null;
  const num = visual ? r?.contrast : a?.peak;
  const status = r?.status ?? (preview ? "Preview" : "Waiting");
  const select = (j: number) => group[j] && setId(group[j].id);
  return (
    <>
      <div className="monitor">
        <section className="viewer card" ref={box}>
          <header>
            <h2>
              <ScanLine />
              Thermal view
            </h2>
            <div className="row">
              {preview ? (
                <div className="seg">
                  <button
                    aria-pressed={!palette}
                    onClick={() => setPalette(false)}
                  >
                    Original
                  </button>
                  <button
                    aria-pressed={palette}
                    onClick={() => setPalette(true)}
                  >
                    Heatmap
                  </button>
                </div>
              ) : (
                <span
                  className={
                    "tag " + (state.running && !state.error ? "Normal" : "")
                  }
                >
                  {state.running && !state.error ? "Monitoring" : "Last frame"}
                </span>
              )}
              {document.fullscreenEnabled && (
                <button
                  className="icon"
                  title="Toggle fullscreen"
                  aria-label="Toggle fullscreen"
                  onClick={() =>
                    document.fullscreenElement
                      ? document.exitFullscreen()
                      : box.current?.requestFullscreen()
                  }
                >
                  <Maximize />
                </button>
              )}
            </div>
          </header>
          <div className={"picture " + (preview && !palette ? "original" : "")}>
            {r?.image ? (
              <img src={r.image} alt="Analyzed frame with marked peak" />
            ) : preview && f ? (
              <img
                src={"/api/data/" + id + (palette ? ".png" : ".jpg")}
                alt={"FLIR C5 study frame " + id}
              />
            ) : (
              <span>{state.error || "Preparing frame…"}</span>
            )}
            {preview && f && (
              <div className="overlay">
                <span>FLIR C5</span>
                <span>{id}</span>
              </div>
            )}
          </div>
          <div className="transport">
            {preview && f ? (
              <>
                <button
                  className="circle"
                  title="Replay study from start"
                  aria-label="Replay study from start"
                  onClick={() => post("replay/" + f.group)}
                >
                  <Play fill="currentColor" />
                </button>
                <select
                  aria-label="Study group"
                  value={f.group}
                  onChange={(e) =>
                    setId(frames.find((z) => z.group === e.target.value)!.id)
                  }
                >
                  {Object.entries(groups).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
                <div className="row pager">
                  <button
                    className="icon"
                    disabled={!i}
                    aria-label="Previous frame"
                    onClick={() => select(i - 1)}
                  >
                    <ChevronLeft />
                  </button>
                  <span>
                    {i + 1} / {group.length}
                  </span>
                  <button
                    disabled={i === group.length - 1}
                    className="icon"
                    aria-label="Next frame"
                    onClick={() => select(i + 1)}
                  >
                    <ChevronRight />
                  </button>
                </div>
              </>
            ) : (
              <>
                <div>
                  <strong>{r?.source || "Source pending"}</strong>
                  <small>{r?.file_id && !r.source.includes(r.file_id) ? r.file_id+" · " : ""}{r && stamp(r.time)}</small>
                </div>
                {state.running ? (
                  <button className="danger" onClick={() => post("stop")}>
                    <Square fill="currentColor" />
                    Stop
                  </button>
                ) : (
                  <button onClick={() => (r ? setPreviewAt(r.id) : examples())}>
                    {r ? "Study preview" : "Change source"}
                  </button>
                )}
              </>
            )}
          </div>
        </section>
        <section className="card insights">
          <header>
            <h2>
              <Activity />
              Frame analysis
            </h2>
            <button
              className="icon"
              aria-label="Detection settings"
              onClick={settings}
            >
              <SlidersHorizontal />
            </button>
          </header>
          <div className="metric">
            <div>
              <span>{visual ? "Visual contrast" : "Peak temperature"}</span>
              <div className="num">
                {num == null ? "—" : num.toFixed(2)}
                <small>{visual ? "pp" : "°C"}</small>
              </div>
            </div>
            <span key={status} className={"tag reading-status " + status}>{status}</span>
          </div>
          {!visual &&
            a &&
            a.min != null &&
            a.peak != null &&
            a.mean != null && (
              <>
                <div className="heatbar">
                  <i
                    style={{
                      left:
                        (100 * (a.mean - a.min)) /
                          Math.max(0.01, a.peak - a.min) +
                        "%",
                    }}
                  />
                </div>
                <div className="minmax">
                  <span>{fmt(a.min)} min</span>
                  <span>{fmt(a.peak)} max</span>
                </div>
              </>
            )}
          <dl>
            {!visual && (
              <>
                <div>
                  <dt>
                    <Activity />
                    Average
                  </dt>
                  <dd>{fmt(a?.mean)}</dd>
                </div>
                <div>
                  <dt>
                    <Flame />
                    Hotspot contrast
                  </dt>
                  <dd>{fmt(a?.contrast)}</dd>
                </div>
              </>
            )}
            <div>
              <dt>
                <Focus />
                {visual ? "Brightest region" : "Peak region"}
              </dt>
              <dd>{a?.zone ?? "—"}</dd>
            </div>
            {visual && r?.confidence != null && (
              <div>
                <dt>Model score</dt>
                <dd>{(r.confidence * 100).toFixed(1)}%</dd>
              </div>
            )}
            {r && !visual && <div><dt>Analyzed area</dt><dd>{r.limits.roi==="full"?"Full frame":r.limits.roi+" third"}</dd></div>}
            {sensor && <div><dt>Peak change</dt><dd>{rate==null?"Collecting samples":rate.toFixed(1)+" °C/min"}</dd></div>}
          </dl>
          <div className={"note " + status}>
            <strong>
              {preview ? <ScanEye /> : <TriangleAlert />}
              {preview
                ? "Study preview"
                : (r?.diagnosis ?? "Waiting for input")}
            </strong>
            <p>
              {preview
                ? "Full-frame readings from a recorded study. The peak can lie outside the bearing."
                : visual
                  ? "Brightness only. Model scores are experimental and cannot rule out corrosion."
                  : r
                    ? "Inspect the highlighted region. Confirm the load and limits before interpreting this reading."
                    : "Start a source to collect readings."}
            </p>
          </div>
          {preview && f ? (
            <button
              className="primary wide"
              onClick={() => post("data/" + id + "/analyze?mode=thermal")}
            >
              Analyze frame
              <ArrowUpRight />
            </button>
          ) : (
            r && (
              <a className="btn wide" href="/api/report.pdf" download>
                <FileDown />
                Inspection report
              </a>
            )
          )}
        </section>
      </div>
      <Trend
        points={preview ? group : readings}
        visual={visual}
        active={preview ? id : ""}
        onPick={preview ? select : undefined}
      />
    </>
  );
}

