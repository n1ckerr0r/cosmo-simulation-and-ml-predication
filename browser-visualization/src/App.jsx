const { useEffect, useMemo, useRef, useState } = React;

const G = 6.67430e-11;
const COLORS = ["#56d99b", "#ffca5f", "#79a9ff", "#ff7c8d", "#b58cff", "#5ed7ff", "#d9f56a", "#f0f3f6"];

function useJson(path, fallback) {
  const [data, setData] = useState(fallback);
  useEffect(() => {
    let cancelled = false;
    fetch(path)
      .then((response) => {
        if (!response.ok) throw new Error(response.statusText);
        return response.json();
      })
      .then((json) => {
        if (!cancelled) setData(json);
      })
      .catch(() => {
        if (!cancelled) setData(fallback);
      });
    return () => {
      cancelled = true;
    };
  }, [path]);
  return data;
}

function accelerations(bodies) {
  return bodies.map((body, i) => {
    const acc = { x: 0, y: 0, z: 0 };
    bodies.forEach((other, j) => {
      if (i === j) return;
      const dx = other.x - body.x;
      const dy = other.y - body.y;
      const dz = other.z - body.z;
      const dist = Math.hypot(dx, dy, dz) + 1e-9;
      const factor = G * other.mass / (dist * dist * dist);
      acc.x += dx * factor;
      acc.y += dy * factor;
      acc.z += dz * factor;
    });
    return acc;
  });
}

function rolloutSystem(bodies, steps, dt) {
  let state = bodies.map((body, index) => ({
    ...body,
    body: index,
    x: Number(body.x),
    y: Number(body.y),
    z: Number(body.z),
    vx: Number(body.vx),
    vy: Number(body.vy),
    vz: Number(body.vz),
    mass: Number(body.mass),
  }));
  const trails = state.map((body) => [[body.x, body.y, body.z]]);

  for (let step = 0; step < steps; step += 1) {
    const acc = accelerations(state);
    state = state.map((body, index) => {
      const next = {
        ...body,
        x: body.x + body.vx * dt + 0.5 * acc[index].x * dt * dt,
        y: body.y + body.vy * dt + 0.5 * acc[index].y * dt * dt,
        z: body.z + body.vz * dt + 0.5 * acc[index].z * dt * dt,
      };
      return next;
    });
    const nextAcc = accelerations(state);
    state = state.map((body, index) => ({
      ...body,
      vx: body.vx + nextAcc[index].x * dt,
      vy: body.vy + nextAcc[index].y * dt,
      vz: body.vz + nextAcc[index].z * dt,
    }));
    state.forEach((body, index) => trails[index].push([body.x, body.y, body.z]));
  }

  return trails;
}

function asScenarioFromSystem(system, trails) {
  return {
    name: system.name,
    id: system.id,
    dt: system.dt,
    points: trails[0]?.length || 0,
    orbitStatus: "predicted_system",
    predictionMode: "only_initial_conditions",
    bodies: system.bodies.map((body, index) => ({
      body: index,
      mass: body.mass,
      label: body.name || `Body ${index}`,
      real: [],
      predicted: trails[index] || [],
      initial: {
        x: body.x,
        y: body.y,
        z: body.z,
        vx: body.vx,
        vy: body.vy,
        vz: body.vz,
      },
    })),
  };
}

function repeated(points, repeats) {
  const output = [];
  for (let i = 0; i < repeats; i += 1) output.push(...points);
  return output;
}

function allPoints(scenario, layers, repeats) {
  const result = [];
  if (!scenario) return [[-1, -1, -1], [1, 1, 1]];
  scenario.bodies.forEach((body) => {
    if (layers.real && body.real) result.push(...body.real);
    if (layers.predicted && body.predicted) result.push(...repeated(body.predicted, repeats));
  });
  return result.length ? result : [[-1, -1, -1], [1, 1, 1]];
}

function bounds3d(points) {
  const xs = points.map((point) => point[0]);
  const ys = points.map((point) => point[1]);
  const zs = points.map((point) => point[2]);
  const center = [
    (Math.min(...xs) + Math.max(...xs)) / 2,
    (Math.min(...ys) + Math.max(...ys)) / 2,
    (Math.min(...zs) + Math.max(...zs)) / 2,
  ];
  const radius = Math.max(...points.map((point) => Math.hypot(point[0] - center[0], point[1] - center[1], point[2] - center[2])), 1);
  return { center, radius };
}

function Viewer({ scenario, layers, controls }) {
  const canvasRef = useRef(null);
  const [frame, setFrame] = useState(0);
  const [camera, setCamera] = useState({ yaw: -0.72, pitch: 0.62 });
  const dragRef = useRef(null);

  useEffect(() => {
    setFrame(0);
  }, [scenario?.id, controls.repeats]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return undefined;
    let animation = 0;
    let lastTime = performance.now();

    function rotate(point, center) {
      const x = point[0] - center[0];
      const y = point[1] - center[1];
      const z = point[2] - center[2];
      if (controls.view === "xy") return [x, y, z];
      if (controls.view === "xz") return [x, z, y];
      if (controls.view === "yz") return [y, z, x];
      const cy = Math.cos(camera.yaw);
      const sy = Math.sin(camera.yaw);
      const cp = Math.cos(camera.pitch);
      const sp = Math.sin(camera.pitch);
      const x1 = x * cy - z * sy;
      const z1 = x * sy + z * cy;
      const y1 = y * cp - z1 * sp;
      const z2 = y * sp + z1 * cp;
      return [x1, y1, z2];
    }

    function drawPoint(ctx, point, bounds, width, height, color, radius) {
      const projected = project(point, bounds, width, height);
      ctx.beginPath();
      ctx.arc(projected.x, projected.y, radius, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.shadowColor = color;
      ctx.shadowBlur = 10;
      ctx.fill();
      ctx.shadowBlur = 0;
    }

    function project(point, bounds, width, height) {
      const rotated = rotate(point, bounds.center);
      const scale = Math.min(width, height) * 0.42 * (controls.zoom / 100) / bounds.radius;
      const depth = controls.view === "3d" ? 1 + rotated[2] / (bounds.radius * 4) : 1;
      return {
        x: width / 2 + rotated[0] * scale * depth,
        y: height / 2 - rotated[1] * scale * depth,
      };
    }

    function drawTrail(ctx, points, bounds, width, height, color, alpha, lineWidth) {
      if (points.length < 2) return;
      ctx.beginPath();
      points.forEach((point, index) => {
        const projected = project(point, bounds, width, height);
        if (index === 0) ctx.moveTo(projected.x, projected.y);
        else ctx.lineTo(projected.x, projected.y);
      });
      ctx.strokeStyle = color;
      ctx.globalAlpha = alpha;
      ctx.lineWidth = lineWidth;
      ctx.stroke();
      ctx.globalAlpha = 1;
    }

    function drawGrid(ctx, bounds, width, height) {
      if (!layers.grid) return;
      const size = bounds.radius;
      ctx.strokeStyle = "rgba(121,169,255,0.11)";
      ctx.lineWidth = 1;
      for (let i = -4; i <= 4; i += 1) {
        const v = (i / 4) * size;
        const lines = [
          [[v, -size, 0], [v, size, 0]],
          [[-size, v, 0], [size, v, 0]],
        ];
        lines.forEach((line) => {
          const a = project([line[0][0] + bounds.center[0], line[0][1] + bounds.center[1], line[0][2] + bounds.center[2]], bounds, width, height);
          const b = project([line[1][0] + bounds.center[0], line[1][1] + bounds.center[1], line[1][2] + bounds.center[2]], bounds, width, height);
          ctx.beginPath();
          ctx.moveTo(a.x, a.y);
          ctx.lineTo(b.x, b.y);
          ctx.stroke();
        });
      }
    }

    function draw(now) {
      const ctx = canvas.getContext("2d");
      const rect = canvas.getBoundingClientRect();
      const ratio = window.devicePixelRatio || 1;
      canvas.width = Math.floor(rect.width * ratio);
      canvas.height = Math.floor(rect.height * ratio);
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      const width = rect.width;
      const height = rect.height;
      ctx.fillStyle = "#090c10";
      ctx.fillRect(0, 0, width, height);
      const gradient = ctx.createRadialGradient(width * 0.54, height * 0.38, 40, width * 0.54, height * 0.38, Math.max(width, height) * 0.75);
      gradient.addColorStop(0, "rgba(36, 51, 62, 0.38)");
      gradient.addColorStop(1, "rgba(9, 12, 16, 0)");
      ctx.fillStyle = gradient;
      ctx.fillRect(0, 0, width, height);

      if (!scenario) {
        ctx.fillStyle = "#93a4b3";
        ctx.fillText("Нет данных", 24, 42);
        animation = requestAnimationFrame(draw);
        return;
      }

      const repeats = controls.cycle ? controls.repeats : 1;
      const maxFrames = Math.max(
        1,
        ...scenario.bodies.map((body) => Math.max(body.real?.length || 0, (body.predicted?.length || 0) * repeats)),
      );
      const current = Math.floor(frame) % maxFrames;
      const bounds = bounds3d(allPoints(scenario, layers, repeats));
      drawGrid(ctx, bounds, width, height);

      scenario.bodies.forEach((body, bodyIndex) => {
        const color = COLORS[bodyIndex % COLORS.length];
        if (layers.real && body.real?.length) {
          const realIndex = Math.min(current, body.real.length - 1);
          drawTrail(ctx, body.real.slice(0, realIndex + 1), bounds, width, height, "#56d99b", 0.5, 1.8);
          drawTrail(ctx, body.real, bounds, width, height, "#56d99b", 0.13, 1);
          drawPoint(ctx, body.real[realIndex], bounds, width, height, color, bodyIndex === 0 ? 5 : 4);
        }
        if (layers.predicted && body.predicted?.length) {
          const series = repeated(body.predicted, repeats);
          const predIndex = Math.min(current, series.length - 1);
          drawTrail(ctx, series.slice(0, predIndex + 1), bounds, width, height, "#ffca5f", 0.64, 1.7);
          drawPoint(ctx, series[predIndex], bounds, width, height, "#ffca5f", 3.5);
        }
      });

      if (controls.playing) {
        const delta = Math.min(64, now - lastTime);
        setFrame((value) => value + (delta / 16.6) * (controls.speed / 10));
      }
      lastTime = now;
      animation = requestAnimationFrame(draw);
    }

    animation = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(animation);
  }, [scenario, layers, controls, frame, camera]);

  function onPointerDown(event) {
    dragRef.current = { x: event.clientX, y: event.clientY };
    event.currentTarget.setPointerCapture(event.pointerId);
  }

  function onPointerMove(event) {
    if (!dragRef.current || controls.view !== "3d") return;
    const dx = event.clientX - dragRef.current.x;
    const dy = event.clientY - dragRef.current.y;
    setCamera((value) => ({
      yaw: value.yaw + dx * 0.006,
      pitch: Math.max(-1.35, Math.min(1.35, value.pitch + dy * 0.006)),
    }));
    dragRef.current = { x: event.clientX, y: event.clientY };
  }

  return (
    <section className="stage">
      <canvas
        ref={canvasRef}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={() => {
          dragRef.current = null;
        }}
      />
      <div className="hud">
        <span>{scenario ? `${scenario.name} · ${controls.view.toUpperCase()}` : "loading"}</span>
        <div className="legend">
          {layers.real && <span><i className="real-dot" /> real CSV</span>}
          {layers.predicted && <span><i className="pred-dot" /> ML prediction</span>}
          <span><i className="manual-dot" /> initial conditions</span>
        </div>
      </div>
    </section>
  );
}

function BodyEditor({ bodies, setBodies }) {
  const keys = ["mass", "x", "y", "z", "vx", "vy", "vz"];
  function update(index, key, value) {
    setBodies((items) => items.map((item, itemIndex) => (itemIndex === index ? { ...item, [key]: key === "name" ? value : Number(value) } : item)));
  }
  return (
    <div className="body-list">
      {bodies.map((body, index) => (
        <div className="body-card" key={`${body.name}-${index}`}>
          <div className="body-title">
            <input value={body.name || `Body ${index}`} onChange={(event) => update(index, "name", event.target.value)} />
            <button onClick={() => setBodies((items) => items.filter((_, itemIndex) => itemIndex !== index))}>×</button>
          </div>
          <div className="body-fields">
            {keys.map((key) => (
              <input key={key} type="number" step="any" value={body[key]} placeholder={key} onChange={(event) => update(index, key, event.target.value)} />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

function CommonControls({ controls, setControls, layers, setLayers }) {
  const views = ["3d", "xy", "xz", "yz"];
  return (
    <>
      <div className="block">
        <h2>Воспроизведение</h2>
        <div className="button-row">
          <button onClick={() => setControls((value) => ({ ...value, playing: !value.playing }))}>{controls.playing ? "Пауза" : "Пуск"}</button>
          <button onClick={() => setControls((value) => ({ ...value, cycle: false, repeats: 1 }))}>Сброс</button>
          <button className={controls.cycle ? "active" : ""} onClick={() => setControls((value) => ({ ...value, cycle: !value.cycle }))}>
            {controls.cycle ? "Цикл вкл" : "Цикл выкл"}
          </button>
        </div>
        <label>Скорость<input type="range" min="1" max="60" value={controls.speed} onChange={(event) => setControls((value) => ({ ...value, speed: Number(event.target.value) }))} /></label>
        <label>Обороты<input type="range" min="1" max="6" value={controls.repeats} onChange={(event) => setControls((value) => ({ ...value, repeats: Number(event.target.value), cycle: true }))} /></label>
      </div>
      <div className="block">
        <h2>Камера</h2>
        <div className="view-grid">
          {views.map((view) => <button key={view} className={controls.view === view ? "active" : ""} onClick={() => setControls((value) => ({ ...value, view }))}>{view.toUpperCase()}</button>)}
        </div>
        <label>Масштаб<input type="range" min="40" max="180" value={controls.zoom} onChange={(event) => setControls((value) => ({ ...value, zoom: Number(event.target.value) }))} /></label>
      </div>
      <div className="block">
        <h2>Слои</h2>
        <div className="checks">
          {["real", "predicted", "grid"].map((key) => (
            <label key={key}><input type="checkbox" checked={layers[key]} onChange={(event) => setLayers((value) => ({ ...value, [key]: event.target.checked }))} /> {key}</label>
          ))}
        </div>
      </div>
    </>
  );
}

function CsvPage({ trajectories, controls, setControls, layers, setLayers }) {
  const [scenarioId, setScenarioId] = useState("");
  const scenarios = trajectories.scenarios || [];
  const scenario = scenarios.find((item) => String(item.id) === String(scenarioId)) || scenarios[0];
  useEffect(() => {
    if (!scenarioId && scenarios[0]) setScenarioId(String(scenarios[0].id));
  }, [scenarios, scenarioId]);

  return (
    <div className="workspace">
      <aside className="sidebar">
        <div className="block">
          <span className="pill">Страница 1</span>
          <h2>CSV предсказания</h2>
          <p className="explain">Здесь проверяем модель на ваших CSV: зеленая линия — реальная симуляция, желтая — модель получила только начальные данные и сама предсказала движение.</p>
          <label>Сценарий<select value={scenario?.id || ""} onChange={(event) => setScenarioId(event.target.value)}>{scenarios.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
          {scenario && (
            <div className="stats">
              <div className="stat"><strong>Режим</strong><span>{scenario.predictionMode === "rollout_from_initial_state" ? "только старт" : "next-step"}</span></div>
              <div className="stat"><strong>Точек</strong><span>{scenario.points}</span></div>
              <div className="stat"><strong>Тел</strong><span>{scenario.bodies.length}</span></div>
              <div className="stat"><strong>Орбита</strong><span>{scenario.orbitStatus}</span></div>
            </div>
          )}
        </div>
        <CommonControls controls={controls} setControls={setControls} layers={layers} setLayers={setLayers} />
        <div className="block">
          <h2>Метрики моделей</h2>
          <div className="metrics">
            {(trajectories.metrics || []).map((metric) => (
              <div className="metric" key={metric.model_name}><strong>{metric.model_name}</strong><span>RMSE {Number(metric.rmse).toPrecision(4)}</span></div>
            ))}
          </div>
        </div>
      </aside>
      <Viewer scenario={scenario} layers={layers} controls={controls} />
    </div>
  );
}

function RealSystemsPage({ systemsData, controls, setControls, layers, setLayers }) {
  const systems = systemsData.systems || [];
  const [systemId, setSystemId] = useState("");
  const selected = systems.find((item) => item.id === systemId) || systems[0];
  const [bodies, setBodies] = useState([]);
  const [steps, setSteps] = useState(3600);
  const [dt, setDt] = useState(0.01);

  useEffect(() => {
    if (!systemId && systems[0]) setSystemId(systems[0].id);
  }, [systems, systemId]);
  useEffect(() => {
    if (selected) {
      setBodies(selected.bodies.map((body) => ({ ...body })));
      setSteps(selected.steps || 3600);
      setDt(selected.dt || 0.01);
    }
  }, [selected?.id]);

  const predictedScenario = useMemo(() => {
    if (!selected || !bodies.length) return null;
    const trails = rolloutSystem(bodies, Number(steps), Number(dt));
    return asScenarioFromSystem({ ...selected, bodies, steps, dt }, trails);
  }, [selected, bodies, steps, dt]);

  return (
    <div className="workspace">
      <aside className="sidebar">
        <div className="block">
          <span className="pill">Страница 2</span>
          <h2>Реальные системы</h2>
          <p className="explain">Здесь идея работы простыми словами: вместо дорогой полной симуляции подаем начальные массы, координаты и скорости известных систем, а модель быстро строит прогноз движения.</p>
          <label>Каталог систем<select value={selected?.id || ""} onChange={(event) => setSystemId(event.target.value)}>{systems.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
          <p className="explain">{selected?.description}</p>
          <div className="stats">
            <div className="stat"><strong>Категория</strong><span>{selected?.category}</span></div>
            <div className="stat"><strong>Тел</strong><span>{bodies.length}</span></div>
            <div className="stat"><strong>Режим</strong><span>только начальные данные</span></div>
          </div>
        </div>
        <CommonControls controls={controls} setControls={setControls} layers={{ ...layers, real: false }} setLayers={setLayers} />
        <div className="block">
          <h2>Параметры прогноза</h2>
          <label>Шаг dt<input type="number" step="any" value={dt} onChange={(event) => setDt(Number(event.target.value))} /></label>
          <label>Количество шагов<input type="number" step="100" value={steps} onChange={(event) => setSteps(Number(event.target.value))} /></label>
        </div>
        <div className="block">
          <h2>Начальные тела</h2>
          <BodyEditor bodies={bodies} setBodies={setBodies} />
          <div className="button-row">
            <button onClick={() => setBodies((items) => [...items, { name: `Body ${items.length}`, mass: 1e9, x: 10, y: 0, z: 0, vx: 0, vy: 2, vz: 0 }])}>+ Тело</button>
            <button onClick={() => selected && setBodies(selected.bodies.map((body) => ({ ...body })))}>Сброс</button>
            <button onClick={() => setControls((value) => ({ ...value, playing: true }))}>Пуск</button>
          </div>
        </div>
      </aside>
      <Viewer scenario={predictedScenario} layers={{ ...layers, real: false, predicted: true }} controls={controls} />
    </div>
  );
}

function App() {
  const trajectories = useJson("/data/trajectories.json", { metrics: [], scenarios: [] });
  const systemsData = useJson("/data/real-systems.json", { systems: [] });
  const [page, setPage] = useState("csv");
  const [controls, setControls] = useState({ playing: true, cycle: false, repeats: 1, speed: 12, view: "xy", zoom: 92 });
  const [layers, setLayers] = useState({ real: true, predicted: true, grid: true });

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand">
          <h1>Cosmo ML</h1>
          <p>понятное меню для предсказания движения космических тел</p>
        </div>
        <nav className="nav">
          <button className={page === "csv" ? "active" : ""} onClick={() => setPage("csv")}>CSV предсказания</button>
          <button className={page === "systems" ? "active" : ""} onClick={() => setPage("systems")}>Реальные системы</button>
        </nav>
      </header>
      {page === "csv" ? (
        <CsvPage trajectories={trajectories} controls={controls} setControls={setControls} layers={layers} setLayers={setLayers} />
      ) : (
        <RealSystemsPage systemsData={systemsData} controls={controls} setControls={setControls} layers={layers} setLayers={setLayers} />
      )}
    </main>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
