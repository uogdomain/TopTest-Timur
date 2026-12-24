SELECT p.id, p.title, u.id AS author_id, i.id AS image_id,
       to_char(p.created_at AT TIME ZONE 'Asia/Omsk', 'DD.MM.YYYY HH24:MI:SS') AS published
FROM posts AS p
JOIN users AS u ON u.id = p.author_id
LEFT JOIN images AS i ON i.id = p.main_image_id
ORDER BY p.created_at DESC, p.id DESC
LIMIT 10;
