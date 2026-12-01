#!/usr/bin/env python3

# script gerado por IA para iniciar na apresentação

"""
manage.py - gerenciador do ambiente cata-junto.
"""
import os, sys, subprocess, shutil, uuid, random, json, socket
import urllib.request, urllib.error, http.cookiejar
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
ENV_PATH = PROJECT_ROOT / ".env"

FORBIDDEN_DB_NAMES = {"mysql","information_schema","performance_schema","sys","test"}

# IDs fixos pra reprodutibilidade
ADMIN_PERSON_ID   = "00000000-0000-0000-0000-000000000001"
ADMIN_CONTRACT_ID = "00000000-0000-0000-0000-000000000002"

SENHA_PADRAO = "Senha123@"

SCHEMA_SQL = r"""
CREATE TABLE IF NOT EXISTS person (
  id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
  cpf VARCHAR(11) NOT NULL UNIQUE,
  name VARCHAR(150) NOT NULL,
  email VARCHAR(255) NOT NULL UNIQUE,
  verified_email BOOLEAN NOT NULL DEFAULT FALSE,
  password_hash VARCHAR(255) NOT NULL,
  phone_number VARCHAR(20) NOT NULL,
  birth_date DATE NOT NULL,
  current_points INT NOT NULL DEFAULT 0,
  active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS role (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(50) NOT NULL UNIQUE,
  active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS contract (
  id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
  person_id CHAR(36) NOT NULL,
  role_id INT NOT NULL,
  responded_by_id CHAR(36) NULL,
  contract_end_by CHAR(36) NULL,
  requested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  responded_at TIMESTAMP NULL,
  status ENUM('pending', 'approved', 'rejected', 'cancelled', 'dismissed') NOT NULL DEFAULT 'pending',
  response_justification TEXT,
  dismissal_justification TEXT,
  contract_end_at TIMESTAMP NULL,
  FOREIGN KEY (person_id) REFERENCES person(id) ON DELETE RESTRICT,
  FOREIGN KEY (role_id) REFERENCES role(id) ON DELETE RESTRICT,
  FOREIGN KEY (responded_by_id) REFERENCES contract(id) ON DELETE SET NULL,
  FOREIGN KEY (contract_end_by) REFERENCES contract(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS collection_location (
  id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
  responsable_email VARCHAR(255) NOT NULL UNIQUE,
  verified_email BOOLEAN NOT NULL DEFAULT FALSE,
  password_hash VARCHAR(255) NOT NULL,
  responsable_phone_number VARCHAR(20) NOT NULL,
  street VARCHAR(200) NOT NULL,
  number VARCHAR(20) NOT NULL,
  neighborhood VARCHAR(100) NOT NULL,
  complement VARCHAR(100),
  city VARCHAR(100) NOT NULL,
  state CHAR(2) NOT NULL,
  cep VARCHAR(10) NOT NULL,
  current_points INT NOT NULL DEFAULT 0,
  active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS material_type (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL UNIQUE,
  price_per_weight DECIMAL(10,2) NOT NULL DEFAULT 0,
  points_per_weight INT NOT NULL DEFAULT 0,
  price_per_unit DECIMAL(10,2) NOT NULL DEFAULT 0,
  points_per_unit INT NOT NULL DEFAULT 0,
  weight_active BOOLEAN NOT NULL DEFAULT TRUE,
  unit_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS prize_type (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL UNIQUE,
  description VARCHAR(500) NOT NULL,
  cost_points INT NOT NULL,
  active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS residential_collection (
  id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
  collected_by CHAR(36) NULL,
  material_type_id INT NOT NULL,
  collected_at TIMESTAMP NULL,
  collect_type ENUM('weight', 'unit') NOT NULL,
  quantity DECIMAL(10,2) NULL,
  observation TEXT,
  active BOOLEAN NOT NULL DEFAULT TRUE,
  collection_location_id CHAR(36) NOT NULL,
  requested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  description TEXT,
  status ENUM('pending', 'completed', 'cancelled', 'rejected') NOT NULL DEFAULT 'pending',
  rejected_by CHAR(36) NULL,
  deactivation_at TIMESTAMP NULL,
  deactivation_justification TEXT,
  conceded_points INT NOT NULL DEFAULT 0,
  FOREIGN KEY (collected_by) REFERENCES contract(id) ON DELETE SET NULL,
  FOREIGN KEY (rejected_by) REFERENCES contract(id) ON DELETE SET NULL,
  FOREIGN KEY (material_type_id) REFERENCES material_type(id) ON DELETE RESTRICT,
  FOREIGN KEY (collection_location_id) REFERENCES collection_location(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS in_person_collection (
  id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
  collected_by CHAR(36) NULL,
  material_type_id INT NOT NULL,
  collected_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  collect_type ENUM('weight', 'unit') NOT NULL,
  quantity DECIMAL(10,2) NOT NULL,
  paid_value DECIMAL(10,2) NOT NULL,
  observation TEXT,
  active BOOLEAN NOT NULL DEFAULT TRUE,
  FOREIGN KEY (collected_by) REFERENCES contract(id) ON DELETE SET NULL,
  FOREIGN KEY (material_type_id) REFERENCES material_type(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS prize_claim (
  id INT AUTO_INCREMENT PRIMARY KEY,
  claimed_by CHAR(36) NOT NULL,
  prize_type_id INT NOT NULL,
  status ENUM('pending', 'completed', 'cancelled', 'rejected') NOT NULL DEFAULT 'pending',
  claimed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  collected_at TIMESTAMP NULL,
  FOREIGN KEY (claimed_by) REFERENCES collection_location(id) ON DELETE RESTRICT,
  FOREIGN KEY (prize_type_id) REFERENCES prize_type(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS person_password_reset (
  id INT AUTO_INCREMENT PRIMARY KEY,
  person_id CHAR(36) NOT NULL,
  email VARCHAR(255) NOT NULL,
  code VARCHAR(6) NOT NULL,
  expires_at TIMESTAMP NOT NULL,
  active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  used_at TIMESTAMP NULL,
  FOREIGN KEY (person_id) REFERENCES person(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS collection_location_password_reset (
  id INT AUTO_INCREMENT PRIMARY KEY,
  collection_location_id CHAR(36) NOT NULL,
  email VARCHAR(255) NOT NULL,
  code VARCHAR(6) NOT NULL,
  expires_at TIMESTAMP NOT NULL,
  active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  used_at TIMESTAMP NULL,
  FOREIGN KEY (collection_location_id) REFERENCES collection_location(id) ON DELETE CASCADE
);

CREATE INDEX idx_person_email ON person(email);
CREATE INDEX idx_person_cpf ON person(cpf);
CREATE INDEX idx_person_active ON person(active);
CREATE INDEX idx_contract_person ON contract(person_id);
CREATE INDEX idx_contract_status ON contract(status);
CREATE INDEX idx_contract_responded_by ON contract(responded_by_id);
CREATE INDEX idx_contract_end_by ON contract(contract_end_by);
CREATE INDEX idx_collection_location_email ON collection_location(responsable_email);
CREATE INDEX idx_collection_location_cep ON collection_location(cep);
CREATE INDEX idx_collection_location_active ON collection_location(active);
CREATE INDEX idx_material_type_name ON material_type(name);
CREATE INDEX idx_residential_collection_collected_by ON residential_collection(collected_by);
CREATE INDEX idx_residential_collection_material ON residential_collection(material_type_id);
CREATE INDEX idx_residential_collection_status ON residential_collection(status);
CREATE INDEX idx_residential_collection_location ON residential_collection(collection_location_id);
CREATE INDEX idx_in_person_collection_collected_by ON in_person_collection(collected_by);
CREATE INDEX idx_in_person_collection_material ON in_person_collection(material_type_id);
CREATE INDEX idx_prize_claim_status ON prize_claim(status);
CREATE INDEX idx_prize_claim_claimed_by ON prize_claim(claimed_by);
CREATE INDEX idx_prize_claim_prize_type ON prize_claim(prize_type_id);
CREATE INDEX idx_prize_type_active ON prize_type(active);
CREATE INDEX idx_person_reset_active ON person_password_reset(person_id, active);
CREATE INDEX idx_person_reset_code ON person_password_reset(code, active);
CREATE INDEX idx_location_reset_active ON collection_location_password_reset(collection_location_id, active);
CREATE INDEX idx_location_reset_code ON collection_location_password_reset(code, active);
"""

SQL_SEED_TEMPLATE = r"""
INSERT INTO role (name, active) VALUES ('admin', 1), ('member', 1);

INSERT INTO person (id, cpf, name, email, verified_email, password_hash,
                    phone_number, birth_date, current_points, active)
VALUES ('{ADMIN_PERSON_ID}', '11111111111', 'Admin', 'admin@catajunto.local',
        1, '{BCRYPT}', '21999999999', '1990-01-01', 0, 1);

INSERT INTO contract (id, person_id, role_id, requested_at, responded_at, status)
SELECT '{ADMIN_CONTRACT_ID}', p.id, r.id, NOW(), NOW(), 'approved'
FROM person p JOIN role r ON r.name = 'admin'
WHERE p.email = 'admin@catajunto.local';

INSERT INTO material_type (name, price_per_weight, points_per_weight,
                           price_per_unit, points_per_unit, weight_active, unit_active)
VALUES
  ('madeira',        0.50, 1, 0.00, 0, TRUE, FALSE),
  ('alumínio',       4.50, 5, 0.10, 1, TRUE, TRUE),
  ('plástico PET',   1.50, 2, 0.05, 1, TRUE, TRUE),
  ('vidro',          0.30, 1, 0.00, 0, TRUE, FALSE),
  ('papel/papelão',  0.80, 1, 0.00, 0, TRUE, FALSE);

INSERT INTO prize_type (name, description, cost_points, active)
VALUES
  ('Garrafa',       'Garrafa térmica 500ml',       50,  TRUE),
  ('Livro',         'Livro de literatura',         100, TRUE),
  ('Guarda-chuva',  'Guarda-chuva dobrável',       150, TRUE),
  ('Mochila',       'Mochila escolar',             200, TRUE),
  ('Cesta básica',  'Cesta básica completa',       300, TRUE);
"""

# Plano dos 19 (além do admin)
PEOPLE_PLAN = (
    [{"action": "approve_member"}] * 8 +
    [{"action": "pending_member"}] * 3 +
    [{"action": "pending_admin"}]  * 1 +
    [{"action": "reject_member"}]  * 2 +
    [{"action": "terminate_member"}] * 2 +
    [{"action": "no_contract"}]    * 3
)

FIRST_NAMES = ["Ana","Bruno","Carla","Diego","Elena"]
LAST_NAMES  = ["Silva","Santos","Oliveira","Souza"]

LOCATIONS_DATA = [
    ("Centro","Rua A","1","Centro","Rio de Janeiro","RJ","20000001"),
    ("Jardim","Rua B","2","Jardim","Rio de Janeiro","RJ","20000002"),
    ("VilaNova","Rua C","3","Vila Nova","Rio de Janeiro","RJ","20000003"),
    ("Parque","Rua D","4","Parque","Rio de Janeiro","RJ","20000004"),
    ("BoaVista","Rua E","5","Boa Vista","Rio de Janeiro","RJ","20000005"),
    ("AltoSerra","Rua F","6","Alto da Serra","Rio de Janeiro","RJ","20000006"),
    ("SaoJorge","Rua G","7","São Jorge","Rio de Janeiro","RJ","20000007"),
]


# ---------- .env ----------

def load_env(path):
    if not path.exists():
        print(f"[erro] .env nao encontrado em {path}"); sys.exit(1)
    env = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line: continue
            k, _, v = line.partition("=")
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


# ---------- SQL ----------

def _find_client():
    for name in ("mariadb", "mysql"):
        if shutil.which(name): return name
    raise RuntimeError("Cliente mariadb/mysql nao encontrado no PATH")

def _mysql_env(env): return {**os.environ, "MYSQL_PWD": env.get("DB_PASSWORD","")}
def _base_cmd(env, with_db=False):
    cmd = [_find_client(), "-h", env.get("DB_HOST","127.0.0.1"),
           "-P", env.get("DB_PORT","3306"), "-u", env.get("DB_USER","root")]
    if with_db: cmd.append(env["DB_NAME"])
    return cmd

def run_sql(env, sql, with_db=False):
    r = subprocess.run(_base_cmd(env, with_db) + ["-e", sql],
                       env=_mysql_env(env), capture_output=True, text=True)
    return r.returncode == 0, r.stdout, r.stderr

def run_sql_file(env, path):
    if not path.exists(): return False, "", f"Arquivo nao encontrado: {path}"
    with open(path, "rb") as f:
        r = subprocess.run(_base_cmd(env, True), stdin=f, env=_mysql_env(env),
                           capture_output=True, text=True)
    return r.returncode == 0, r.stdout, r.stderr

def test_connection(env):
    ok, _, err = run_sql(env, "SELECT 1")
    if not ok:
        print(f"[erro] Falha ao conectar em {env.get('DB_HOST')}:{env.get('DB_PORT')}")
        if err.strip(): print(f"       {err.strip()}")
    return ok

def db_exists(env):
    ok, out, _ = run_sql(env,
        f"SELECT SCHEMA_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME='{env['DB_NAME']}'")
    return ok and env["DB_NAME"] in out

def _bcrypt_hash(plaintext):
    r = subprocess.run(["php","-r", f"echo password_hash({json.dumps(plaintext)}, PASSWORD_BCRYPT);"],
                       capture_output=True, text=True, timeout=10)
    return r.stdout.strip()


# ---------- Backend check ----------

def _backend_alive(host, port, timeout=3):
    """Verifica se há processo escutando na porta (independente de auth/rotas)."""
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True
    except OSError:
        return False


# ---------- HTTP client ----------

class API:
    def __init__(self, base_url):
        self.base_url = base_url
        self.cookiejar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cookiejar))

    def request(self, method, path, body=None):
        url = self.base_url + path
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        try:
            resp = self.opener.open(req, timeout=30)
            return resp.status, json.loads(resp.read().decode() or "null")
        except urllib.error.HTTPError as e:
            content = e.read().decode() or "null"
            try: return e.code, json.loads(content)
            except json.JSONDecodeError: return e.code, content
        except Exception as e:
            return 0, str(e)

    def post(self, path, body=None): return self.request("POST", path, body)
    def put (self, path, body=None): return self.request("PUT",  path, body)
    def get (self, path):            return self.request("GET",  path)


# ---------- Actions ----------

def start_backend(env):
    host = env.get("BACKEND_HOST","0.0.0.0")
    port = env.get("BACKEND_PORT")
    if not port:
        print("[erro] BACKEND_PORT nao definida no .env"); return
    cmd = ["php","-S",f"{host}:{port}","-t","src/public","src/public/boot.php"]
    print(f"[info] Iniciando backend em http://{host}:{port}")
    print("[info] Ctrl+C para encerrar.\n")
    try: subprocess.run(cmd, cwd=PROJECT_ROOT, check=False)
    except FileNotFoundError: print("[erro] 'php' nao encontrado no PATH.")
    except KeyboardInterrupt: print("\n[info] Backend encerrado.")


def create_database(env):
    if not test_connection(env): return
    db = env["DB_NAME"]
    if db_exists(env):
        print(f"[info] Banco '{db}' ja existe.")
    else:
        ok, _, err = run_sql(env, f"CREATE DATABASE `{db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        if not ok: print(f"[erro] {err.strip()}"); return
        print(f"[ok] Banco '{db}' criado.")
    print("[info] Aplicando schema...")
    ok, _, err = run_sql(env, SCHEMA_SQL, with_db=True)
    if not ok: print(f"[erro] Schema:\n{err.strip()}"); return
    print("[ok] Schema aplicado.")


def drop_database(env):
    if not test_connection(env): return
    db = env["DB_NAME"]
    if db in FORBIDDEN_DB_NAMES:
        print(f"[erro] Recusando dropar banco protegido: '{db}'"); return
    if not db_exists(env):
        print(f"[info] Banco '{db}' nao existe."); return
    confirm = input(f"Confirmar DROP DATABASE `{db}`? (s/N): ").strip().lower()
    if confirm != "s": print("[info] Cancelado."); return
    ok, _, err = run_sql(env, f"DROP DATABASE `{db}`")
    if not ok: print(f"[erro] {err.strip()}"); return
    print(f"[ok] Banco '{db}' removido.")


def _get_name(idx):
    """Pessoa (idx 0 = admin). Combinações únicas: 5×4 = 20."""
    first = FIRST_NAMES[idx % 5]
    last  = LAST_NAMES [(idx // 5) % 4]
    return first, last


def populate_database(env):
    """Popula via SQL (admin/roles/materials/prizes) + API (pessoas, contratos, coletas).
    Faz drop+create+schema automaticamente no inicio — sempre comeca limpo."""
    if not test_connection(env): return

    db = env["DB_NAME"]
    if db in FORBIDDEN_DB_NAMES:
        print(f"[erro] Recusando dropar banco protegido: '{db}'"); return

    # 0) Reset automatico
    print(f"[seed] Resetando banco `{db}` (drop + create + schema)...")
    ok, _, err = run_sql(env, f"DROP DATABASE IF EXISTS `{db}`")
    if not ok: print(f"[erro] Drop: {err.strip()}"); return
    ok, _, err = run_sql(env, f"CREATE DATABASE `{db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    if not ok: print(f"[erro] Create: {err.strip()}"); return
    ok, _, err = run_sql(env, SCHEMA_SQL, with_db=True)
    if not ok: print(f"[erro] Schema: {err.strip()}"); return

    # 1) SQL seed
    print("[seed] Inserindo roles, admin, contract do admin, materials, prizes...")
    bcrypt = _bcrypt_hash(SENHA_PADRAO)
    if not bcrypt:
        print("[erro] Falha ao gerar hash via PHP."); return
    sql_seed = SQL_SEED_TEMPLATE.format(ADMIN_PERSON_ID=ADMIN_PERSON_ID,
                                        ADMIN_CONTRACT_ID=ADMIN_CONTRACT_ID,
                                        BCRYPT=bcrypt)
    ok, _, err = run_sql(env, sql_seed, with_db=True)
    if not ok: print(f"[erro] SQL seed:\n{err.strip()}"); return
    print("[seed] SQL OK.")

    # 2) Backend check (socket, sem depender de auth/rotas)
    host = env.get("BACKEND_HOST","127.0.0.1")
    port = env.get("BACKEND_PORT","8000")
    base_url = f"http://{host}:{port}"
    print(f"[seed] Verificando backend em {base_url}...")
    if not _backend_alive(host, port):
        print(f"[erro] Nenhum processo escutando em {host}:{port}.")
        print("[info] Inicie o backend (opcao 1) em outro terminal e rode 'Popular' de novo.")
        return

    # 3) Login admin
    admin = API(base_url)
    st, _ = admin.post("/login/person", {"email":"admin@catajunto.local","password":SENHA_PADRAO})
    if st != 200: print(f"[erro] Login admin: {st}"); return

    # 4) Listas
    _, mats_list = admin.get("/material-type")
    _, prizes_list = admin.get("/prize-type")
    mats = {m["name"]: m for m in mats_list}
    prizes = {p["name"]: p for p in prizes_list}
    _, roles_list = admin.get("/role")
    role_by_name = {r["name"]: r for r in roles_list}

    # 5) 19 pessoas
    print("[seed] Criando 19 pessoas via API...")
    people = []
    for i, plan in enumerate(PEOPLE_PLAN):
        first, last = _get_name(i + 1)
        email = f"{first.lower()}.{last.lower()}@catajunto.local"
        payload = {
            "email": email,
            "phone_number": f"2199999{i+1:04d}",
            "cpf": f"{i+2:011d}",
            "name": f"{first} {last}",
            "birth_date": f"19{70 + i % 30:02d}-{1 + i % 12:02d}-{1 + i % 28:02d}",
            "password": SENHA_PADRAO,
        }
        st, resp = API(base_url).post("/person", payload)
        if st != 201: print(f"[erro] POST /person ({email}): {st} {resp}"); return
        p = {"id": resp["id"], "email": email, "plan": plan, "session": API(base_url)}
        p["session"].post("/login/person", {"email": email, "password": SENHA_PADRAO})
        people.append(p)
    print(f"[seed] {len(people)} pessoas criadas.")

    # 6) 7 locais
    print("[seed] Criando 7 locais via API...")
    locations = []
    for i, (slug, rua, num, bairro, cidade, estado, cep) in enumerate(LOCATIONS_DATA):
        email = f"{slug.lower()}@catajunto.local"
        payload = {
            "responsable_email": email, "password": SENHA_PADRAO,
            "responsable_phone_number": f"213333{i+1:04d}",
            "street": rua, "number": num, "neighborhood": bairro,
            "complement": f"Sala {i+1}",
            "city": cidade, "state": estado, "cep": cep,
        }
        st, resp = API(base_url).post("/collection-location", payload)
        if st != 201: print(f"[erro] POST /collection-location: {st} {resp}"); return
        loc = {"id": resp["id"], "email": email, "session": API(base_url), "points": 0}
        loc["session"].post("/login/location", {"email": email, "password": SENHA_PADRAO})
        locations.append(loc)
    print(f"[seed] {len(locations)} locais criados.")

    # 7) Contratos
    print("[seed] Criando contratos...")
    member_role = role_by_name["member"]["id"]
    admin_role  = role_by_name["admin"]["id"]

    for p in people:
        act = p["plan"]["action"]
        if act == "no_contract": continue
        role_id = admin_role if act == "pending_admin" else member_role
        st, resp = p["session"].post("/contract", {"role_id": role_id})
        if st != 201: print(f"[erro] POST /contract ({p['email']}): {st} {resp}"); return
        p["contract_id"] = resp["id"]

    # 8) Admin acts
    for p in people:
        act = p["plan"]["action"]
        cid = p.get("contract_id")
        if not cid: continue
        if act in ("approve_member", "terminate_member"):
            st, _ = admin.put(f"/contract/{cid}/approve", {})
            if st != 200: print(f"[erro] approve: {st}"); return
            if act == "terminate_member":
                st, _ = admin.put(f"/contract/{cid}/terminate",
                                  {"justification": "Desligamento por reestruturacao."})
                if st != 200: print(f"[erro] terminate: {st}"); return
        elif act == "reject_member":
            st, _ = admin.put(f"/contract/{cid}/reject",
                              {"justification": "Documentacao incompleta."})
            if st != 200: print(f"[erro] reject: {st}"); return
    print("[seed] Contratos processados.")

    # 9) Criar residential requests
    active_members = [p for p in people if p["plan"]["action"] == "approve_member"]
    random.seed(42)
    per_member_target = [random.randint(3, 6) for _ in active_members]  # 24-48 completions
    target_completed = sum(per_member_target)
    target_rejected = 3
    target_pending  = 9
    total_needed    = target_completed + target_rejected + target_pending

    print(f"[seed] Criando {total_needed} residential requests...")
    mat_names = list(mats.keys())
    base, extra = divmod(total_needed, len(locations))
    pending_pool = []  # [(loc_id, mat_name, collect_type, coll_id)]
    for i, loc in enumerate(locations):
        n = base + (1 if i < extra else 0)
        for _ in range(n):
            mat_name = random.choice(mat_names)
            m = mats[mat_name]
            if m["weight_active"] and m["unit_active"]:
                ctype = random.choice(["weight", "unit"])
            elif m["weight_active"]:
                ctype = "weight"
            else:
                ctype = "unit"
            st, resp = loc["session"].post("/requested-residential-collections", {
                "material_type_id": m["id"], "collect_type": ctype,
                "description": "Solicitacao de coleta residencial.",
            })
            if st != 201: print(f"[erro] create residential: {st} {resp}"); return
            pending_pool.append((loc["id"], mat_name, ctype, resp["id"]))
    random.shuffle(pending_pool)

    # 10) Admin rejeita 3
    rejected_items = pending_pool[:target_rejected]
    completed_items = pending_pool[target_rejected:target_rejected + target_completed]

    for _, _, _, cid in rejected_items:
        st, body = admin.put(f"/residential-collection/{cid}/reject", {
            "rejected_by_id": ADMIN_CONTRACT_ID,
            "justification": "Material nao aceito nesta unidade.",
        })
        if st != 200: print(f"[erro] reject residential: {st} {body}"); return

    # 11) Membros completam
    assignments = []
    for i, m in enumerate(active_members):
        assignments.extend([m] * per_member_target[i])
    random.shuffle(assignments)

    for member, (loc_id, mat_name, ctype, cid) in zip(assignments, completed_items):
        m = mats[mat_name]
        if ctype == "weight":
            quantity = round(random.uniform(2, 40), 2)
            pts = int(quantity * m["points_per_weight"])
        else:
            quantity = random.randint(1, 20)
            pts = int(quantity * m["points_per_unit"])
        st, _ = member["session"].put(f"/residential-collection/{cid}/complete",
                                      {"quantity": quantity})
        if st != 200: print(f"[erro] complete: {st}"); return
        for loc in locations:
            if loc["id"] == loc_id:
                loc["points"] += pts
                break
    print(f"[seed] {len(completed_items)} coletas completadas, {len(rejected_items)} rejeitadas.")

    # 12) In-person
    print("[seed] Criando in-person collections...")
    ip_per_member = [random.randint(3, 5) for _ in active_members]
    for i, member in enumerate(active_members):
        for _ in range(ip_per_member[i]):
            mat_name = random.choice(mat_names)
            m = mats[mat_name]
            if m["weight_active"] and m["unit_active"]:
                ctype = random.choice(["weight", "unit"])
            elif m["weight_active"]:
                ctype = "weight"
            else:
                ctype = "unit"
            if ctype == "weight":
                quantity = round(random.uniform(1, 30), 2)
                paid = round(quantity * float(m["price_per_weight"]), 2)
            else:
                quantity = random.randint(1, 15)
                paid = round(quantity * float(m["price_per_unit"]), 2)
            st, _ = member["session"].post("/in-person-collection", {
                "material_type_id": m["id"], "collect_type": ctype,
                "quantity": quantity, "paid_value": paid,
            })
            if st != 201: print(f"[erro] in-person: {st}"); return
    print("[seed] In-person collections criadas.")

    # 13) Prize claims
    print("[seed] Criando prize claims...")
    eligible = [loc for loc in locations if loc["points"] > 0]
    eligible.sort(key=lambda l: l["points"], reverse=True)
    claim_ids = []
    for loc in eligible[:3]:
        affordable = [p for p in prizes.values() if p["cost_points"] <= loc["points"]]
        if not affordable: continue
        prize = random.choice(affordable)
        st, resp = loc["session"].post("/prize-claim", {"prize_type_id": prize["id"]})
        if st != 201:
            print(f"[warn] prize claim falhou: {st} {resp}")
            continue
        claim_ids.append(resp["id"])
        loc["points"] -= prize["cost_points"]

    # 14) Admin completa 1, rejeita 1
    for i, cid in enumerate(claim_ids):
        if i == 0:
            admin.put(f"/prize-claim/{cid}/complete")
        elif i == 1:
            admin.put(f"/prize-claim/{cid}/reject")
        # i == 2 fica pending

    print(f"[seed] {len(claim_ids)} prize claims criadas.")
    print("\n[OK] Popular concluido com sucesso.")


# ---------- Menu ----------

def menu(env):
    while True:
        print("\n=== cata-junto | gerenciador ===")
        print("0 - Sair")
        print("1 - Iniciar servidor backend")
        print("2 - Criar banco")
        print("3 - Popular banco (reset automatico)")
        print("4 - Deletar banco")
        choice = input("> ").strip()
        if choice == "0": print("Ate mais."); return
        elif choice == "1": start_backend(env)
        elif choice == "2": create_database(env)
        elif choice == "3": populate_database(env)
        elif choice == "4": drop_database(env)
        else: print("[aviso] Opcao invalida.")


def main():
    env = load_env(ENV_PATH)
    menu(env)


if __name__ == "__main__":
    main()
