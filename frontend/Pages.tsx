import { useState, useEffect, useRef } from "react";
import {
  Search,
  Download,
  Play,
  Camera,
  Flame,
  FileUp,
  Check,
  Database,
  X,
  Radio,
  Wind,
} from "lucide-react";
import {
  type Store,
  type Post,
  type Frame,
  type Session,
  groups,
  fmt,
  stamp,
  get,
} from "./model";

export function Data({ frames, post }: { frames: Frame[]; post: Post }) {
  const [q, setQ] = useState(""),
    [group, setGroup] = useState("CML"),
    [page, setPage] = useState(0);
  const list = frames.filter(
    (f) =>
      (!group || f.group === group) &&
      f.id.toLowerCase().includes(q.toLowerCase()),
  );
  return (
    <>
      <div className="filter">
        <label>
          <Search />
          <input
            placeholder="Find a frame"
            aria-label="Find a frame"
            value={q}
            onChange={(e) => {
              setQ(e.target.value);
              setPage(0);
            }}
          />
        </label>
        <select
          aria-label="Filter by load"
          value={group}
          onChange={(e) => {
            setGroup(e.target.value);
            setPage(0);
          }}
        >
          <option value="">All groups</option>
          <Groups />
        </select>
        <span>{list.length} frames</span>
        {group && (
          <>
            <a className="btn" href={"/api/data/" + group + ".mp4"} download>
              <Download />
              MP4
            </a>
            <button className="primary" onClick={() => post("replay/" + group)}>
              <Play />
              Replay group
            </button>
          </>
        )}
      </div>
      <p className="dataset-note">The number printed on each FLIR photo is the camera reticle reading. Frame peak is the highest temperature anywhere in the sensor grid. The camera palette can rescale between photos.</p>
      <div className="gallery">
        {list.slice(page * 12, page * 12 + 12).map((f) => (
          <article key={f.id} className="card">
            <img src={"/api/data/" + f.id + ".jpg"} alt={f.id} loading="lazy" />
            <header>
              <b>{f.id}</b>
              <span title="Highest temperature anywhere in the embedded sensor grid">Frame peak {fmt(f.peak)}</span>
            </header>
            <p>{groups[f.group]}</p>
            <div className="row">
              <button
                onClick={() => post("data/" + f.id + "/analyze?mode=thermal")}
              >
                Thermal
              </button>
              <button
                onClick={() => post("data/" + f.id + "/analyze?mode=visual")}
              >
                Classify
              </button>
              <a href={"/api/data/" + f.id + ".jpg"} download>
                JPG
              </a>
              <a href={"/api/data/" + f.id + ".csv"} download>
                CSV
              </a>
            </div>
          </article>
        ))}
      </div>
      {!list.length ? (
        <p>No matching frames.</p>
      ) : (
        <div className="pagination">
          <button disabled={!page} onClick={() => setPage(page - 1)}>
            Previous
          </button>
          {page + 1} of {Math.ceil(list.length / 12)}
          <button
            disabled={(page + 1) * 12 >= list.length}
            onClick={() => setPage(page + 1)}
          >
            Next
          </button>
        </div>
      )}
      <p>
        Recorded images from Kulkarni, Kundu and Simha.{" "}
        <a
          href="https://doi.org/10.17632/pymtdhfzbj.2"
          target="_blank"
          rel="noreferrer"
        >
          Mendeley Data v2
        </a>{" "}
        · CC BY 4.0. MP4 files are visual slideshows. CSV files contain
        full-scene Celsius measurements.
      </p>
    </>
  );
}
function Groups() {
  return (
    <>
      {Object.entries(groups).map(([k, v]) => (
        <option key={k} value={k}>
          {v}
        </option>
      ))}
    </>
  );
}
export function Records({
  state,
  events,
  post,
}: {
  state: Store;
  events: boolean;
  post: Post;
}) {
  const [q, setQ] = useState(""),
    [open, setOpen] = useState(false),
    [sessions, setSessions] = useState<Session[]>([]),
    [runs, setRuns] = useState(false),
    [failed, setFailed] = useState(false);
  useEffect(() => {
    if (!runs) return;
    const refresh = () =>
      get("sessions")
        .then((s) => {
          setSessions(s);
          setFailed(false);
        })
        .catch(() => setFailed(true));
    refresh();
    const timer = setInterval(refresh, 3000);
    return () => clearInterval(timer);
  }, [runs]);
  const rows = (events ? state.alerts : state.history)
    .filter(
      (r) =>
        (!open || !r.ack) &&
        [r.source, r.status, r.diagnosis, r.zone, stamp(r.time)]
          .join(" ")
          .toLowerCase()
          .includes(q.toLowerCase()),
    )
    .reverse();
  return (
    <section className="card records">
      <div className="filter">
        {!runs && (
          <label>
            <Search />
            <input
              aria-label="Search records"
              placeholder="Search records"
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </label>
        )}
        {events ? (
          <label>
            <input
              type="checkbox"
              checked={open}
              onChange={(e) => setOpen(e.target.checked)}
            />
            Unacknowledged only
          </label>
        ) : (
          <>
            <div className="seg">
              <button aria-pressed={!runs} onClick={() => setRuns(false)}>
                Readings
              </button>
              <button aria-pressed={runs} onClick={() => setRuns(true)}>
                Sessions
              </button>
            </div>
            <a className="btn" href="/api/history.csv" download>
              <Download />
              All readings
            </a>
          </>
        )}
      </div>
      <div className="scroll">
        {runs ? (
          <table>
            <thead>
              <tr>
                {[
                  "Session",
                  "Source",
                  "Started",
                  "Ended",
                  "Frames",
                  "Alerts",
                  "Peak",
                  "Export",
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {sessions.map((s) => (
                <tr key={s.id}>
                  <td>#{s.id}</td>
                  <td>{s.source}</td>
                  <td>{stamp(s.started)}</td>
                  <td>{s.ended ? stamp(s.ended) : "—"}</td>
                  <td>{s.frames}</td>
                  <td>{s.alerts}</td>
                  <td>{fmt(s.peak)}</td>
                  <td>
                    <a download href={"/api/history.csv?session=" + s.id}>
                      CSV
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <table>
            <thead>
              <tr>
                {[
                  "Time",
                  "Source",
                  "Status",
                  "Region",
                  "Peak",
                  ...(events
                    ? ["Assessment", "Review"]
                    : ["Average", "Contrast"]),
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id}>
                  <td>{stamp(r.time)}</td>
                  <td>{r.source}</td>
                  <td>
                    <span className={"tag " + r.status}>{r.status}</span>
                  </td>
                  <td>{r.zone}</td>
                  <td>{fmt(r.peak)}</td>
                  {events ? (
                    <>
                      <td>{r.diagnosis}</td>
                      <td>
                        {r.ack ? (
                          "Acknowledged"
                        ) : (
                          <button onClick={() => post("ack/" + r.id)}>
                            <Check />
                            Acknowledge
                          </button>
                        )}
                      </td>
                    </>
                  ) : (
                    <>
                      <td>{fmt(r.mean)}</td>
                      <td>
                        {r.peak == null ? r.contrast + " pp" : fmt(r.contrast)}
                      </td>
                    </>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      {runs && failed ? (
        <p>Session list unavailable.</p>
      ) : (
        !(runs ? sessions : rows).length && (
          <p className="empty">No matching records.</p>
        )
      )}
    </section>
  );
}
export function Modal({
  name,
  close,
  post,
  state,
}: {
  name: string;
  close: () => void;
  post: Post;
  state: Store;
}) {
  const ref = useRef<HTMLDialogElement>(null),
    [group, setGroup] = useState("CML"),
    [err, setErr] = useState("");
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  const s = state.settings;
  return (
    <dialog
      ref={ref}
      aria-label={name}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <div className="modal">
        <header>
          <h2>{name}</h2>
          <button className="icon" aria-label="Close" onClick={close}>
            <X />
          </button>
        </header>
        {name === "Detection settings" ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const config = new FormData(e.currentTarget);
              const warning = Number(config.get("warning")),
                critical = Number(config.get("critical"));
              if (critical <= warning)
                return setErr("Critical must exceed warning.");
              post("settings", {
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                  warning,
                  critical,
                  rise: Number(config.get("rise")),
                  roi: config.get("roi"),
                }),
              });
            }}
          >
            <p>
              Apply to subsequent readings. Verify these demonstration limits
              for your motor and load.
            </p>
            <label>
              Thermal region
              <select name="roi" defaultValue={s.roi || "full"}>
                <option value="full">Full frame</option>
                <option value="left">Left third</option>
                <option value="center">Center third</option>
                <option value="right">Right third</option>
              </select>
            </label>
            <label>
              Warning temperature (°C)
              <input
                type="number"
                required
                name="warning"
                min="-100"
                max="999"
                step="any"
                defaultValue={s.warning}
              />
            </label>
            <label>
              Critical temperature (°C)
              <input
                type="number"
                required
                name="critical"
                min="-100"
                max="1000"
                step="any"
                defaultValue={s.critical}
              />
            </label>
            <label>
              Contrast limit
              <input
                type="number"
                required
                name="rise"
                min=".01"
                max="1000"
                step="any"
                defaultValue={s.rise}
              />
            </label>
            <p>
              Peak minus the 75th percentile, in °C or brightness percentage
              points. Regions apply only to thermal data.
            </p>
            {err && <p role="alert">{err}</p>}
            <button className="primary wide">Save settings</button>
          </form>
        ) : name === "Import file" ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const body = new FormData(e.currentTarget);
              post("upload?radiometric=" + body.has("raw"), { body });
            }}
          >
            <p>
              Choose an image, video or rectangular Celsius CSV without headers.
              A new input replaces the active source.
            </p>
            <label className="file">
              <FileUp />
              Choose a local file
              <input
                required
                name="file"
                type="file"
                accept=".jpg,.jpeg,.png,.bmp,.mp4,.avi,.mov,.csv,.mkv,.webm,.m4v"
              />
            </label>
            <label className="check">
              <input type="checkbox" name="raw" />
              Extract Celsius data from a FLIR JPEG
            </label>
            <p>
              Other images and videos show brightness only. Use white-hot
              imagery for visual review.
            </p>
            <button className="primary wide">Analyze file</button>
          </form>
        ) : name === "Connect camera" ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              post(
                "camera?index=" + new FormData(e.currentTarget).get("index"),
              );
            }}
          >
            <p>
              Use a USB thermal camera with a white-hot video stream. Standard
              video has no temperature measurements.
            </p>
            <label>
              Device index
              <input
                type="number"
                min="0"
                max="15"
                name="index"
                defaultValue={0}
                required
              />
            </label>
            <button className="primary wide">
              <Camera />
              Start USB camera
            </button>
            <hr />
            <p>
              For a radiometric device, use bridge.py to send Celsius matrices
              to the local HTTP endpoint.
            </p>
            <button type="button" className="wide" onClick={() => post("live")}>
              <Radio />
              Wait for Celsius stream
            </button>
          </form>
        ) : (
          <>
            <p>Start a new input to replace the current source.</p>
            <h3>Recorded study</h3>
            <div className="row">
              <select
                aria-label="Replay group"
                value={group}
                onChange={(e) => setGroup(e.target.value)}
              >
                <Groups />
              </select>
              <button
                className="primary"
                onClick={() => post("replay/" + group)}
              >
                <Play />
                Replay
              </button>
            </div>
            <p>
              File order at about two images per second. The original timing is
              unknown.
            </p>
            <h3>Simulated streams</h3>
            <div className="row">
              <button onClick={() => post("demo?mode=normal")}>
                <Wind />
                Normal
              </button>
              <button onClick={() => post("demo?mode=hot")}>
                <Flame />
                Localized heat
              </button>
            </div>
            <h3>Bearing classifier</h3>
            <div className="row">
              <button onClick={() => post("example/healthy")}>
                Healthy sample
              </button>
              <button onClick={() => post("example/corroded")}>
                Corroded sample
              </button>
            </div>
            <p>
              The study model missed all 76 corrosion cases at no load. A
              healthy prediction cannot rule out damage.
            </p>
            <h3>FLIR temperature grids</h3>
            <div className="row">
              <button onClick={() => post("grid/healthy")}>
                Healthy study
              </button>
              <button onClick={() => post("grid/corroded")}>
                Corroded study
              </button>
            </div>
            <a className="btn wide" href="#dataset" onClick={close}>
              <Database />
              Browse all frames
            </a>
          </>
        )}
      </div>
    </dialog>
  );
}

