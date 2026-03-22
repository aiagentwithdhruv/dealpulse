-- DealPulse: Core tables — tenants, users, teams

CREATE TABLE tenants (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  slug text NOT NULL UNIQUE,
  plan text DEFAULT 'starter',
  settings jsonb DEFAULT '{}',
  deepgram_api_key_encrypted text,
  recording_retention_days integer DEFAULT 365,
  max_calls_per_month integer DEFAULT 500,
  max_seats integer DEFAULT 5,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE teams (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  name text NOT NULL,
  manager_id uuid,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE users (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES tenants(id),
  auth_id uuid UNIQUE,
  email text NOT NULL,
  display_name text NOT NULL,
  role user_role_enum NOT NULL,
  team_id uuid REFERENCES teams(id),
  status text DEFAULT 'active',
  avatar_url text,
  notification_preferences jsonb DEFAULT '{}',
  metadata jsonb DEFAULT '{}',
  last_active_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

-- Add FK for teams.manager_id after users table exists
ALTER TABLE teams ADD CONSTRAINT fk_teams_manager FOREIGN KEY (manager_id) REFERENCES users(id);

CREATE INDEX idx_users_org ON users(organization_id);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_team ON users(team_id);
CREATE UNIQUE INDEX idx_users_email_org ON users(email, organization_id);
CREATE INDEX idx_teams_org ON teams(organization_id);
CREATE INDEX idx_teams_manager ON teams(manager_id);
