-- Portable SQL (SQLite for local/CI; PostgreSQL: BIGSERIAL/TIMESTAMPTZ equivalents in migrations).
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, tg_id INTEGER NOT NULL UNIQUE, username TEXT, first_name TEXT,
  lang TEXT NOT NULL DEFAULT 'uz' CHECK(lang IN('uz','ru','en')), notif INTEGER NOT NULL DEFAULT 1, blocked INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS trees(id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL UNIQUE REFERENCES users(id), name TEXT NOT NULL,
  invite_code TEXT NOT NULL UNIQUE, answers_set INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tree_questions(tree_id INTEGER NOT NULL REFERENCES trees(id), pos INTEGER NOT NULL CHECK(pos BETWEEN 0 AND 11),
  qid TEXT NOT NULL, correct INTEGER CHECK(correct BETWEEN 0 AND 3), PRIMARY KEY(tree_id,pos));
CREATE TABLE IF NOT EXISTS invitations(id INTEGER PRIMARY KEY, tree_id INTEGER NOT NULL REFERENCES trees(id), invitee_id INTEGER NOT NULL REFERENCES users(id),
  created_at TEXT NOT NULL, UNIQUE(tree_id,invitee_id));
CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY, tree_id INTEGER NOT NULL REFERENCES trees(id), friend_id INTEGER NOT NULL REFERENCES users(id),
  score INTEGER NOT NULL CHECK(score BETWEEN 0 AND 12), submitted_at TEXT NOT NULL, UNIQUE(tree_id,friend_id));
CREATE TABLE IF NOT EXISTS attempt_answers(attempt_id INTEGER NOT NULL REFERENCES attempts(id), pos INTEGER NOT NULL, choice INTEGER NOT NULL, PRIMARY KEY(attempt_id,pos));
CREATE TABLE IF NOT EXISTS user_rewards(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), code TEXT NOT NULL, reason TEXT NOT NULL,
  created_at TEXT NOT NULL, UNIQUE(user_id,code));
CREATE TABLE IF NOT EXISTS wishes(id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id), recipient_id INTEGER REFERENCES users(id),
  text TEXT NOT NULL, created_at TEXT NOT NULL, deleted INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), kind TEXT NOT NULL, payload TEXT NOT NULL,
  created_at TEXT NOT NULL, sent_at TEXT, dedupe TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY, reporter_id INTEGER NOT NULL REFERENCES users(id), target TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit_logs(id INTEGER PRIMARY KEY, actor_tg_id INTEGER NOT NULL, action TEXT NOT NULL, detail TEXT, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_attempts_tree ON attempts(tree_id, score DESC);
CREATE INDEX IF NOT EXISTS ix_wishes_owner ON wishes(owner_id);
CREATE TABLE IF NOT EXISTS gifts(id INTEGER PRIMARY KEY, tree_id INTEGER NOT NULL REFERENCES trees(id), from_id INTEGER NOT NULL REFERENCES users(id),
  kind TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(tree_id,from_id,kind));

CREATE TABLE IF NOT EXISTS card_drafts(user_id INTEGER PRIMARY KEY REFERENCES users(id), step TEXT NOT NULL, data TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reminder_log(user_id INTEGER NOT NULL REFERENCES users(id), day TEXT NOT NULL, slot INTEGER NOT NULL, sent_at TEXT NOT NULL, PRIMARY KEY(user_id, day, slot));

CREATE TABLE IF NOT EXISTS box_letters(id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id), sender_id INTEGER NOT NULL REFERENCES users(id),
  text TEXT NOT NULL, created_at TEXT NOT NULL, reported INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS ix_box_owner ON box_letters(owner_id);

CREATE TABLE IF NOT EXISTS box_groups(id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id), name TEXT NOT NULL, code TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS box_group_members(group_id INTEGER NOT NULL REFERENCES box_groups(id), user_id INTEGER NOT NULL REFERENCES users(id), joined_at TEXT NOT NULL, PRIMARY KEY(group_id,user_id));
CREATE TABLE IF NOT EXISTS box_group_letters(id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL REFERENCES box_groups(id), sender_id INTEGER NOT NULL REFERENCES users(id), text TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_bgl_group ON box_group_letters(group_id);
