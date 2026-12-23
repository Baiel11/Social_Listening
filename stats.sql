SELECT (SELECT count(*) FROM accounts) AS accounts,
       (SELECT count(*) FROM posts) AS posts,
       (SELECT count(*) FROM comments) AS comments,
       (SELECT count(*) FROM comments WHERE parent_id IS NOT NULL) AS replies,
       (SELECT count(*) FROM metrics) AS metrics;
