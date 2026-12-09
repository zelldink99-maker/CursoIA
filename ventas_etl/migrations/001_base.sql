CREATE TABLE organizations(id uuid PRIMARY KEY, name text NOT NULL);
CREATE TABLE users(
    id uuid PRIMARY KEY, org uuid NOT NULL REFERENCES organizations,
    email text UNIQUE NOT NULL, password text NOT NULL,
    role text NOT NULL CHECK(role IN ('administrador','operador','analista'))
);
CREATE TABLE sessions(
    token text PRIMARY KEY, account uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    csrf text NOT NULL, expires timestamptz NOT NULL
);
CREATE TABLE uploads(
    id uuid PRIMARY KEY, org uuid NOT NULL REFERENCES organizations,
    digest text NOT NULL, filename text NOT NULL, suffix text NOT NULL,
    created timestamptz DEFAULT now(), UNIQUE(org,digest)
);
CREATE TABLE runs(
    id uuid PRIMARY KEY, org uuid NOT NULL REFERENCES organizations,
    upload uuid NOT NULL REFERENCES uploads, actor uuid NOT NULL REFERENCES users,
    fingerprint text NOT NULL, sheet text NOT NULL, mapping jsonb NOT NULL,
    accepted integer NOT NULL, rejected jsonb NOT NULL, created timestamptz DEFAULT now(),
    UNIQUE(org,fingerprint)
);
CREATE TABLE sales(
    org uuid NOT NULL REFERENCES organizations, sale text NOT NULL, line text NOT NULL,
    run uuid NOT NULL REFERENCES runs, day date NOT NULL, product text NOT NULL,
    category text NOT NULL, region text NOT NULL, quantity integer NOT NULL,
    net numeric(20,0) NOT NULL, PRIMARY KEY(org,sale,line)
);
CREATE INDEX sales_filters ON sales(org,day,region,category);
CREATE TABLE schedules(
    id uuid PRIMARY KEY, org uuid NOT NULL REFERENCES organizations,
    run uuid NOT NULL REFERENCES runs, actor uuid NOT NULL REFERENCES users,
    frequency text NOT NULL CHECK(frequency IN ('diaria','semanal','mensual')),
    active boolean NOT NULL DEFAULT true, next_run timestamptz NOT NULL,
    last_run timestamptz, last_result text
);
CREATE TABLE chats(
    id uuid PRIMARY KEY, owner uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    question text NOT NULL, answer jsonb NOT NULL, created timestamptz DEFAULT now()
);
CREATE TABLE audit(
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    org uuid NOT NULL REFERENCES organizations, actor uuid NOT NULL REFERENCES users,
    action text NOT NULL, created timestamptz DEFAULT now()
);

