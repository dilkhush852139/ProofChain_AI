-- ProofChain AI - PostgreSQL schema (generated from backend/app/models.py)
-- The backend also creates these tables automatically on startup.
CREATE EXTENSION IF NOT EXISTS vector;  -- pgvector, reserved for semantic search (not used by the MVP)

CREATE TABLE agent_runs (
	run_id SERIAL NOT NULL, 
	evidence_id VARCHAR(40), 
	agent_name VARCHAR(60), 
	agent_version VARCHAR(20), 
	status VARCHAR(20), 
	output JSON, 
	started_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (run_id)
);
CREATE INDEX ix_agent_runs_evidence_id ON agent_runs (evidence_id);

CREATE TABLE audit_logs (
	log_id SERIAL NOT NULL, 
	user_id INTEGER, 
	evidence_id VARCHAR(40), 
	action VARCHAR(200), 
	detail TEXT, 
	timestamp TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (log_id)
);

CREATE TABLE evidence_relationships (
	relationship_id SERIAL NOT NULL, 
	evidence_id VARCHAR(40), 
	source_id VARCHAR(80), 
	target_id VARCHAR(80), 
	relation VARCHAR(60), 
	node_data JSON, 
	PRIMARY KEY (relationship_id)
);
CREATE INDEX ix_evidence_relationships_evidence_id ON evidence_relationships (evidence_id);

CREATE TABLE forensic_results (
	result_id SERIAL NOT NULL, 
	evidence_id VARCHAR(40), 
	findings JSON, 
	metadata_info JSON, 
	forensic_score FLOAT, 
	metadata_score FLOAT, 
	PRIMARY KEY (result_id)
);
CREATE INDEX ix_forensic_results_evidence_id ON forensic_results (evidence_id);

CREATE TABLE reports (
	report_id SERIAL NOT NULL, 
	evidence_id VARCHAR(40), 
	report_url VARCHAR(500), 
	report_hash VARCHAR(64), 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (report_id)
);
CREATE INDEX ix_reports_evidence_id ON reports (evidence_id);

CREATE TABLE risk_assessments (
	assessment_id SERIAL NOT NULL, 
	evidence_id VARCHAR(40), 
	risk_score FLOAT, 
	category VARCHAR(40), 
	components JSON, 
	explanations JSON, 
	recommendations JSON, 
	needs_human_review BOOLEAN, 
	review_reasons JSON, 
	confidence FLOAT, 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (assessment_id)
);
CREATE INDEX ix_risk_assessments_evidence_id ON risk_assessments (evidence_id);

CREATE TABLE users (
	user_id SERIAL NOT NULL, 
	name VARCHAR(120) NOT NULL, 
	email VARCHAR(200) NOT NULL, 
	password_hash VARCHAR(300) NOT NULL, 
	role VARCHAR(30), 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (user_id)
);
CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE cases (
	case_id SERIAL NOT NULL, 
	user_id INTEGER, 
	title VARCHAR(200) NOT NULL, 
	domain VARCHAR(50), 
	description TEXT, 
	status VARCHAR(30), 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (case_id), 
	FOREIGN KEY(user_id) REFERENCES users (user_id)
);
CREATE INDEX ix_cases_user_id ON cases (user_id);

CREATE TABLE human_reviews (
	review_id SERIAL NOT NULL, 
	evidence_id VARCHAR(40), 
	reviewer_id INTEGER, 
	comments TEXT, 
	decision VARCHAR(40), 
	created_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (review_id), 
	FOREIGN KEY(reviewer_id) REFERENCES users (user_id)
);
CREATE INDEX ix_human_reviews_evidence_id ON human_reviews (evidence_id);

CREATE TABLE evidence (
	evidence_id VARCHAR(40) NOT NULL, 
	case_id INTEGER, 
	file_name VARCHAR(255), 
	file_type VARCHAR(20), 
	file_size INTEGER, 
	file_hash VARCHAR(64), 
	file_url VARCHAR(500), 
	status VARCHAR(30), 
	uploaded_at TIMESTAMP WITHOUT TIME ZONE, 
	extracted_text TEXT, 
	extraction JSON, 
	PRIMARY KEY (evidence_id), 
	FOREIGN KEY(case_id) REFERENCES cases (case_id)
);
CREATE INDEX ix_evidence_case_id ON evidence (case_id);

CREATE TABLE claims (
	claim_id SERIAL NOT NULL, 
	evidence_id VARCHAR(40), 
	claim_type VARCHAR(40), 
	claim_text TEXT, 
	status VARCHAR(20), 
	explanation TEXT, 
	confidence FLOAT, 
	PRIMARY KEY (claim_id), 
	FOREIGN KEY(evidence_id) REFERENCES evidence (evidence_id)
);
CREATE INDEX ix_claims_evidence_id ON claims (evidence_id);

CREATE TABLE sources (
	source_id SERIAL NOT NULL, 
	claim_id INTEGER, 
	source_url VARCHAR(500), 
	source_type VARCHAR(40), 
	note TEXT, 
	retrieved_at TIMESTAMP WITHOUT TIME ZONE, 
	PRIMARY KEY (source_id), 
	FOREIGN KEY(claim_id) REFERENCES claims (claim_id)
);
CREATE INDEX ix_sources_claim_id ON sources (claim_id);
