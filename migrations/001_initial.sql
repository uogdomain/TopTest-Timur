CREATE TABLE images (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    local_path text NOT NULL UNIQUE CHECK (local_path ~ '^[0-9a-f]{32}[.](png|jpg)$'),
    mime_type text NOT NULL CHECK (mime_type IN ('image/png','image/jpeg')),
    size_bytes bigint NOT NULL CHECK (size_bytes BETWEEN 1 AND 2097152)
);

CREATE TABLE users (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username varchar(20) NOT NULL UNIQUE CHECK (username ~ '^[A-Za-z0-9]{3,20}$'),
    phone varchar(12) NOT NULL UNIQUE CHECK (phone ~ '^[+][0-9]{11}$'),
    first_name varchar(20) NOT NULL CHECK (length(trim(first_name)) >= 3),
    last_name varchar(20) NOT NULL CHECK (length(trim(last_name)) >= 3),
    birth_day date NOT NULL,
    password_hash text NOT NULL,
    status varchar(8) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    avatar_id bigint REFERENCES images(id)
);

CREATE TABLE posts (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    author_id bigint NOT NULL REFERENCES users(id),
    title varchar(40) NOT NULL CHECK (trim(title) <> ''),
    description varchar(100) NOT NULL CHECK (trim(description) <> ''),
    content varchar(1000) NOT NULL CHECK (trim(content) <> ''),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    main_image_id bigint REFERENCES images(id)
);

CREATE INDEX posts_newest ON posts(created_at DESC, id DESC);
CREATE INDEX posts_by_author ON posts(author_id);
