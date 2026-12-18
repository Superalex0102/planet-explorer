import http from 'node:http';
import { readFile } from 'node:fs/promises';
import pg from 'pg';

const { Pool } = pg;
const planets = JSON.parse(await readFile(new URL('./planets.json', import.meta.url), 'utf8'));
const password = process.env.DB_PASSWORD_FILE
  ? (await readFile(process.env.DB_PASSWORD_FILE, 'utf8')).trim()
  : process.env.DB_PASSWORD;

if (!password) throw new Error('Set DB_PASSWORD_FILE or DB_PASSWORD.');
if (!process.env.DB_NAME || !process.env.DB_USER) {
  throw new Error('Set DB_NAME and DB_USER.');
}

const pool = new Pool({
  host: process.env.DB_HOST || 'db',
  port: Number(process.env.DB_PORT || 5432),
  database: process.env.DB_NAME,
  user: process.env.DB_USER,
  password,
  max: 10,
  connectionTimeoutMillis: 5000,
  idleTimeoutMillis: 30000
});
pool.on('error', (error) => console.error('Idle database connection:', error.message));

async function initializeDatabase() {
  const client = await pool.connect();
  try {
    await client.query('BEGIN');
    // Serialize initialization when multiple API replicas start together.
    await client.query('SELECT pg_advisory_xact_lock(73821904)');
    await client.query(`
      CREATE TABLE IF NOT EXISTS planets (
        id text PRIMARY KEY, position integer NOT NULL UNIQUE,
        name text NOT NULL, category text NOT NULL, tagline text NOT NULL,
        summary text NOT NULL, fact text NOT NULL,
        diameter_km integer NOT NULL, distance_mkm numeric NOT NULL,
        orbital_period text NOT NULL, rotation_period text NOT NULL,
        source_url text NOT NULL
      );
      CREATE TABLE IF NOT EXISTS saved_planets (
        planet_id text PRIMARY KEY REFERENCES planets(id) ON DELETE CASCADE,
        saved_at timestamptz NOT NULL DEFAULT now()
      );
    `);
    for (const p of planets) {
      await client.query(`
        INSERT INTO planets (id, position, name, category, tagline, summary, fact,
          diameter_km, distance_mkm, orbital_period, rotation_period, source_url)
        VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)
        ON CONFLICT (id) DO UPDATE SET position=EXCLUDED.position, name=EXCLUDED.name,
          category=EXCLUDED.category, tagline=EXCLUDED.tagline, summary=EXCLUDED.summary,
          fact=EXCLUDED.fact, diameter_km=EXCLUDED.diameter_km, distance_mkm=EXCLUDED.distance_mkm,
          orbital_period=EXCLUDED.orbital_period, rotation_period=EXCLUDED.rotation_period,
          source_url=EXCLUDED.source_url
      `, [p.id, p.position, p.name, p.category, p.tagline, p.summary, p.fact,
        p.diameter_km, p.distance_mkm, p.orbital_period, p.rotation_period, p.source_url]);
    }
    await client.query('COMMIT');
  } catch (error) {
    await client.query('ROLLBACK').catch(() => {});
    throw error;
  } finally {
    client.release();
  }
}

function send(response, status, body) {
  response.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff'
  });
  response.end(body === undefined ? undefined : JSON.stringify(body));
}

const server = http.createServer(async (request, response) => {
  const path = new URL(request.url, 'http://localhost').pathname;
  try {
    if (request.method === 'GET' && path === '/health') {
      await pool.query('SELECT 1 FROM planets LIMIT 1');
      return send(response, 200, { status: 'ok' });
    }
    if (request.method === 'GET' && path === '/api/planets') {
      const { rows } = await pool.query(`
        SELECT p.*, (s.planet_id IS NOT NULL) AS saved
        FROM planets p LEFT JOIN saved_planets s ON s.planet_id = p.id
        ORDER BY p.position
      `);
      return send(response, 200, rows);
    }
    const saved = path.match(/^\/api\/saved\/([a-z]+)$/);
    if (saved && (request.method === 'PUT' || request.method === 'DELETE')) {
      const id = saved[1];
      const exists = await pool.query('SELECT 1 FROM planets WHERE id=$1', [id]);
      if (!exists.rowCount) return send(response, 404, { error: 'Planet not found.' });
      if (request.method === 'PUT') {
        await pool.query('INSERT INTO saved_planets (planet_id) VALUES ($1) ON CONFLICT DO NOTHING', [id]);
      } else {
        await pool.query('DELETE FROM saved_planets WHERE planet_id=$1', [id]);
      }
      return send(response, 200, { id, saved: request.method === 'PUT' });
    }
    return send(response, 404, { error: 'Not found.' });
  } catch (error) {
    console.error('Request failed:', error.message);
    return send(response, 503, { error: 'The service is temporarily unavailable.' });
  }
});

for (let attempt = 1; attempt <= 30; attempt++) {
  try {
    await initializeDatabase();
    break;
  } catch (error) {
    console.error(`Database initialization attempt ${attempt}: ${error.message}`);
    if (attempt === 30) {
      await pool.end();
      process.exit(1);
    }
    await new Promise((resolve) => setTimeout(resolve, 2000));
  }
}

server.listen(Number(process.env.PORT || 3000), '0.0.0.0', () => console.log('Planet Explorer API ready.'));
for (const signal of ['SIGTERM', 'SIGINT']) {
  process.on(signal, () => {
    server.close(async () => {
      await pool.end();
      process.exit(0);
    });
  });
}
