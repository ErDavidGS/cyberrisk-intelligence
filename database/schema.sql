-- Generated from SQLAlchemy Base.metadata, PostgreSQL 15+

-- Create the database separately, then run this script only on an empty database.


CREATE TABLE assets (
	id SERIAL NOT NULL, 
	name VARCHAR(160) NOT NULL, 
	hostname VARCHAR(255) NOT NULL, 
	ip_address VARCHAR(64) NOT NULL, 
	asset_type VARCHAR(80) NOT NULL, 
	owner VARCHAR(160) NOT NULL, 
	environment VARCHAR(50) NOT NULL, 
	criticality INTEGER NOT NULL, 
	status VARCHAR(40) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
)

;

CREATE INDEX ix_assets_name ON assets (name);


CREATE TABLE automation_runs (
	id SERIAL NOT NULL, 
	workflow VARCHAR(100) NOT NULL, 
	status VARCHAR(30) NOT NULL, 
	result JSON NOT NULL, 
	started_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	finished_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id)
)

;


CREATE TABLE epss_scores (
	id SERIAL NOT NULL, 
	cve_id VARCHAR(32) NOT NULL, 
	score_date VARCHAR(10) NOT NULL, 
	epss FLOAT NOT NULL, 
	percentile FLOAT NOT NULL, 
	fetched_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (cve_id, score_date)
)

;

CREATE INDEX ix_epss_scores_cve_id ON epss_scores (cve_id);


CREATE TABLE incidents (
	id SERIAL NOT NULL, 
	title VARCHAR(350) NOT NULL, 
	description TEXT NOT NULL, 
	status VARCHAR(40) NOT NULL, 
	severity VARCHAR(30) NOT NULL, 
	owner VARCHAR(160) NOT NULL, 
	evidence TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	closed_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id)
)

;


CREATE TABLE kev_entries (
	id SERIAL NOT NULL, 
	cve_id VARCHAR(32) NOT NULL, 
	vendor VARCHAR(180) NOT NULL, 
	product VARCHAR(180) NOT NULL, 
	name VARCHAR(350) NOT NULL, 
	date_added VARCHAR(10) NOT NULL, 
	due_date VARCHAR(10) NOT NULL, 
	required_action TEXT NOT NULL, 
	description TEXT NOT NULL, 
	ransomware_use VARCHAR(32) NOT NULL, 
	source_version VARCHAR(50) NOT NULL, 
	active BOOLEAN NOT NULL, 
	fetched_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
)

;

CREATE UNIQUE INDEX ix_kev_entries_cve_id ON kev_entries (cve_id);


CREATE TABLE permissions (
	id SERIAL NOT NULL, 
	code VARCHAR(128) NOT NULL, 
	description VARCHAR(255) NOT NULL, 
	PRIMARY KEY (id)
)

;

CREATE UNIQUE INDEX ix_permissions_code ON permissions (code);


CREATE TABLE roles (
	id SERIAL NOT NULL, 
	name VARCHAR(64) NOT NULL, 
	description VARCHAR(255) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
)

;


CREATE TABLE sync_runs (
	id SERIAL NOT NULL, 
	started_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	finished_at TIMESTAMP WITH TIME ZONE, 
	status VARCHAR(30) NOT NULL, 
	source VARCHAR(70) NOT NULL, 
	kev_version VARCHAR(70) NOT NULL, 
	kev_count INTEGER NOT NULL, 
	epss_count INTEGER NOT NULL, 
	alerts_created INTEGER NOT NULL, 
	tickets_created INTEGER NOT NULL, 
	error TEXT NOT NULL, 
	PRIMARY KEY (id)
)

;


CREATE TABLE system_settings (
	id SERIAL NOT NULL, 
	key VARCHAR(120) NOT NULL, 
	value TEXT NOT NULL, 
	description VARCHAR(255) NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (key)
)

;


CREATE TABLE vulnerabilities (
	id SERIAL NOT NULL, 
	cve_id VARCHAR(32) NOT NULL, 
	title VARCHAR(350) NOT NULL, 
	description TEXT NOT NULL, 
	cvss FLOAT, 
	severity VARCHAR(32) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
)

;

CREATE UNIQUE INDEX ix_vulnerabilities_cve_id ON vulnerabilities (cve_id);


CREATE TABLE alerts (
	id SERIAL NOT NULL, 
	dedup_key VARCHAR(160) NOT NULL, 
	asset_id INTEGER, 
	cve_id VARCHAR(32) NOT NULL, 
	title VARCHAR(350) NOT NULL, 
	severity VARCHAR(32) NOT NULL, 
	status VARCHAR(40) NOT NULL, 
	details TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (dedup_key), 
	FOREIGN KEY(asset_id) REFERENCES assets (id)
)

;


CREATE TABLE asset_vulnerabilities (
	id SERIAL NOT NULL, 
	asset_id INTEGER NOT NULL, 
	vulnerability_id INTEGER NOT NULL, 
	status VARCHAR(40) NOT NULL, 
	detected_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	notes TEXT NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (asset_id, vulnerability_id), 
	FOREIGN KEY(asset_id) REFERENCES assets (id) ON DELETE CASCADE, 
	FOREIGN KEY(vulnerability_id) REFERENCES vulnerabilities (id) ON DELETE CASCADE
)

;

CREATE INDEX ix_asset_vulnerabilities_vulnerability_id ON asset_vulnerabilities (vulnerability_id);

CREATE INDEX ix_asset_vulnerabilities_asset_id ON asset_vulnerabilities (asset_id);


CREATE TABLE risk_evaluations (
	id SERIAL NOT NULL, 
	asset_id INTEGER NOT NULL, 
	vulnerability_id INTEGER NOT NULL, 
	score FLOAT NOT NULL, 
	priority VARCHAR(30) NOT NULL, 
	kev BOOLEAN NOT NULL, 
	epss FLOAT, 
	evaluated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	reasoning TEXT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(asset_id) REFERENCES assets (id), 
	FOREIGN KEY(vulnerability_id) REFERENCES vulnerabilities (id)
)

;


CREATE TABLE role_permissions (
	id SERIAL NOT NULL, 
	role_id INTEGER NOT NULL, 
	permission_id INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (role_id, permission_id), 
	FOREIGN KEY(role_id) REFERENCES roles (id) ON DELETE CASCADE, 
	FOREIGN KEY(permission_id) REFERENCES permissions (id) ON DELETE CASCADE
)

;


CREATE TABLE users (
	id SERIAL NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	full_name VARCHAR(160) NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	role_id INTEGER NOT NULL, 
	active BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	last_login_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	FOREIGN KEY(role_id) REFERENCES roles (id)
)

;

CREATE UNIQUE INDEX ix_users_email ON users (email);


CREATE TABLE ai_executions (
	id SERIAL NOT NULL, 
	user_id INTEGER, 
	provider VARCHAR(30) NOT NULL, 
	prompt TEXT NOT NULL, 
	response TEXT NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
)

;


CREATE TABLE audit_logs (
	id SERIAL NOT NULL, 
	user_id INTEGER, 
	role VARCHAR(64), 
	session_id VARCHAR(64), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	ip_address VARCHAR(64), 
	module VARCHAR(80) NOT NULL, 
	action VARCHAR(80) NOT NULL, 
	resource VARCHAR(256), 
	outcome VARCHAR(24) NOT NULL, 
	authorized BOOLEAN NOT NULL, 
	http_method VARCHAR(10), 
	status_code INTEGER, 
	correlation_id VARCHAR(32), 
	details JSON NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
)

;

CREATE INDEX ix_audit_logs_created_at ON audit_logs (created_at);


CREATE TABLE generated_reports (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	kind VARCHAR(40) NOT NULL, 
	format VARCHAR(10) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	filters JSON NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
)

;


CREATE TABLE notifications (
	id SERIAL NOT NULL, 
	user_id INTEGER, 
	title VARCHAR(250) NOT NULL, 
	message TEXT NOT NULL, 
	read BOOLEAN NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
)

;


CREATE TABLE password_resets (
	id SERIAL NOT NULL, 
	user_id INTEGER NOT NULL, 
	token_hash VARCHAR(64) NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	used BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id), 
	UNIQUE (token_hash)
)

;


CREATE TABLE sessions (
	id VARCHAR(64) NOT NULL, 
	user_id INTEGER NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	revoked BOOLEAN NOT NULL, 
	ip_address VARCHAR(64), 
	user_agent VARCHAR(256), 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
)

;


CREATE TABLE tickets (
	id SERIAL NOT NULL, 
	dedup_key VARCHAR(160), 
	alert_id INTEGER, 
	title VARCHAR(350) NOT NULL, 
	status VARCHAR(40) NOT NULL, 
	priority VARCHAR(30) NOT NULL, 
	assignee VARCHAR(160) NOT NULL, 
	remediation TEXT NOT NULL, 
	due_at TIMESTAMP WITH TIME ZONE, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	resolved_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	UNIQUE (dedup_key), 
	FOREIGN KEY(alert_id) REFERENCES alerts (id)
)

;
