-- Per-user data overview for the DevPilot database (read-only).
--
-- Every table is already tied to a user through foreign keys:
--
--   users -> github_accounts -> repositories -> project_configurations
--                                            -> issues -> issue_analyses
--                                                      -> engineering_plans
--   users -> user_sessions
--
-- so "all data for one user" never needs a copied user_id column; it
-- is always reachable by following those links. This query shows the
-- result in one table. Run it in Beekeeper Studio.

SELECT
    u.username,
    u.email,
    u.last_login,
    ga.github_username,
    (SELECT count(*) FROM user_sessions s
        WHERE s.user_id = u.id)                          AS sessions,
    (SELECT count(*) FROM repositories r
        WHERE r.github_account_id = ga.id)               AS repositories,
    (SELECT count(*) FROM project_configurations pc
        JOIN repositories r ON r.id = pc.repository_id
        WHERE r.github_account_id = ga.id)               AS configurations,
    (SELECT count(*) FROM issues i
        JOIN repositories r ON r.id = i.repository_id
        WHERE r.github_account_id = ga.id)               AS issues,
    (SELECT count(*) FROM issue_analyses a
        JOIN issues i ON i.id = a.issue_id
        JOIN repositories r ON r.id = i.repository_id
        WHERE r.github_account_id = ga.id)               AS analyses,
    (SELECT count(*) FROM engineering_plans p
        JOIN issues i ON i.id = p.issue_id
        JOIN repositories r ON r.id = i.repository_id
        WHERE r.github_account_id = ga.id)               AS plans
FROM users u
LEFT JOIN github_accounts ga ON ga.user_id = u.id
ORDER BY u.created_at;

-- One user's repositories (replace the username):
--   SELECT r.*
--   FROM repositories r
--   JOIN github_accounts ga ON ga.id = r.github_account_id
--   JOIN users u ON u.id = ga.user_id
--   WHERE u.username = 'Hitesh-1501';
