INSERT INTO users (Username, Password, Departamento, Cargo)
SELECT 'cri.tapiaa@duocuc.cl', 'Duoc.2026', 'Desarrollo', 'Devops'
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM users WHERE Username = 'cri.tapiaa@duocuc.cl');

INSERT INTO users (Username, Password, Departamento, Cargo)
SELECT 'gi.borzone@duocuc.cl', 'Duoc.2026', 'Desarrollo', 'Devops'
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM users WHERE Username = 'gi.borzone@duocuc.cl');

SELECT ID, Username FROM users ORDER BY ID;
SELECT username, value FROM radcheck ORDER BY username;
