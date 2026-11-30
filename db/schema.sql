-- SQLite 3. Тек бос оқу дерекқорында орындаңыз.
-- Барлық тұлғалар мен email мекенжайлары ойдан шығарылған.
-- Уақыт: Asia/Qyzylorda, жергілікті ISO-8601 YYYY-MM-DD HH:MM:SS.
PRAGMA foreign_keys = ON;
BEGIN IMMEDIATE;

CREATE TABLE roles (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE user_roles (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    role_id INTEGER NOT NULL REFERENCES roles(id) ON DELETE RESTRICT,
    PRIMARY KEY (user_id, role_id)
);
CREATE TABLE halls (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    floor INTEGER NOT NULL CHECK (floor > 0)
);
CREATE TABLE tariffs (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    rate_per_minute INTEGER NOT NULL CHECK (rate_per_minute > 0)
);
CREATE TABLE computers (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    hall_id INTEGER NOT NULL REFERENCES halls(id),
    tariff_id INTEGER NOT NULL REFERENCES tariffs(id),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1))
);
CREATE TABLE bookings (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    computer_id INTEGER NOT NULL REFERENCES computers(id),
    starts_at TEXT NOT NULL CHECK (
        length(starts_at) = 19 AND datetime(starts_at) IS NOT NULL
        AND datetime(starts_at) = starts_at),
    duration_minutes INTEGER NOT NULL CHECK (
        duration_minutes BETWEEN 15 AND 360 AND duration_minutes % 15 = 0),
    total_kzt INTEGER NOT NULL CHECK (total_kzt > 0),
    status TEXT NOT NULL CHECK (status IN ('confirmed','cancelled','completed')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE payments (
    id INTEGER PRIMARY KEY,
    booking_id INTEGER NOT NULL UNIQUE REFERENCES bookings(id),
    amount_kzt INTEGER NOT NULL CHECK (amount_kzt > 0),
    status TEXT NOT NULL CHECK (status IN ('pending','paid','refunded')),
    provider_ref TEXT NOT NULL UNIQUE
);
CREATE TABLE notifications (
    id INTEGER PRIMARY KEY,
    booking_id INTEGER NOT NULL REFERENCES bookings(id),
    channel TEXT NOT NULL CHECK (channel = 'email'),
    message TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('queued','sent','failed'))
);
CREATE INDEX idx_bookings_computer_time ON bookings(computer_id, status, starts_at);
CREATE INDEX idx_bookings_user ON bookings(user_id);
CREATE INDEX idx_computers_hall ON computers(hall_id);
CREATE INDEX idx_notifications_booking ON notifications(booking_id);

-- [start, end): шекарасы жанасатын екі брондау рұқсат етіледі.
-- Триггер INSERT/UPDATE кезінде қайталап тексереді; жазу SQLite-де тізбектеледі.
CREATE TRIGGER bookings_no_overlap_insert BEFORE INSERT ON bookings
WHEN NEW.status = 'confirmed'
BEGIN
    SELECT RAISE(ABORT, 'computer_unavailable')
    WHERE NOT EXISTS (SELECT 1 FROM computers WHERE id=NEW.computer_id AND is_active=1);
    SELECT RAISE(ABORT, 'booking_conflict') WHERE EXISTS (
        SELECT 1 FROM bookings b
        WHERE b.computer_id=NEW.computer_id AND b.status='confirmed'
          AND b.starts_at < datetime(NEW.starts_at, '+' || NEW.duration_minutes || ' minutes')
          AND NEW.starts_at < datetime(b.starts_at, '+' || b.duration_minutes || ' minutes')
    );
END;
CREATE TRIGGER bookings_no_overlap_update BEFORE UPDATE ON bookings
WHEN NEW.status = 'confirmed'
BEGIN
    SELECT RAISE(ABORT, 'computer_unavailable')
    WHERE NOT EXISTS (SELECT 1 FROM computers WHERE id=NEW.computer_id AND is_active=1);
    SELECT RAISE(ABORT, 'booking_conflict') WHERE EXISTS (
        SELECT 1 FROM bookings b
        WHERE b.id != NEW.id AND b.computer_id=NEW.computer_id AND b.status='confirmed'
          AND b.starts_at < datetime(NEW.starts_at, '+' || NEW.duration_minutes || ' minutes')
          AND NEW.starts_at < datetime(b.starts_at, '+' || b.duration_minutes || ' minutes')
    );
END;

INSERT INTO roles VALUES (1,'client'),(2,'admin'),(3,'operator'),(4,'auditor'),(5,'manager');
-- DEMO_ONLY_* - әдейі жарамсыз хэштер, осы деректермен кіру іске асырылмаған.
INSERT INTO users(id,full_name,email,password_hash) VALUES
 (1,'Demo Client One','client1@example.invalid','DEMO_ONLY_1'),
 (2,'Demo Client Two','client2@example.invalid','DEMO_ONLY_2'),
 (3,'Demo Operator','operator@example.invalid','DEMO_ONLY_3'),
 (4,'Demo Admin','admin@example.invalid','DEMO_ONLY_4'),
 (5,'Demo Auditor','auditor@example.invalid','DEMO_ONLY_5');
INSERT INTO user_roles VALUES (1,1),(2,1),(3,3),(4,2),(4,5),(5,4);
INSERT INTO halls VALUES (1,'Standard',1),(2,'Arena',1),(3,'VIP',2),(4,'Bootcamp',2),(5,'Quiet',2);
INSERT INTO tariffs VALUES (1,'Standard',10),(2,'Arena',12),(3,'VIP',20),(4,'Bootcamp',15),(5,'Quiet',8);
INSERT INTO computers VALUES
 (1,'PC-01',1,1,1),(2,'PC-02',1,1,1),(3,'PC-03',2,2,1),
 (4,'PC-04',3,3,1),(5,'PC-05',4,4,1),(6,'PC-06',5,5,0);
-- total_kzt - брондау кезінде келісілген баға; кейінгі тариф өзгерісі оны өзгертпейді.
INSERT INTO bookings(id,user_id,computer_id,starts_at,duration_minutes,total_kzt,status) VALUES
 (1,1,1,'2026-12-07 18:00:00',60,600,'confirmed'),
 (2,2,1,'2026-12-07 19:00:00',60,600,'confirmed'),
 (3,1,3,'2026-12-07 18:00:00',60,720,'confirmed'),
 (4,2,4,'2026-12-07 18:00:00',60,1200,'cancelled'),
 (5,1,5,'2026-12-06 18:00:00',60,900,'completed');
INSERT INTO payments VALUES
 (1,1,600,'paid','DEMO-PAY-001'),(2,2,600,'pending','DEMO-PAY-002'),
 (3,3,720,'paid','DEMO-PAY-003'),(4,4,1200,'refunded','DEMO-PAY-004'),
 (5,5,900,'paid','DEMO-PAY-005');
INSERT INTO notifications VALUES
 (1,1,'email','Booking 1 confirmed','sent'),(2,2,'email','Booking 2 confirmed','queued'),
 (3,3,'email','Booking 3 confirmed','sent'),(4,4,'email','Booking 4 cancelled','sent'),
 (5,5,'email','Booking 5 completed','failed');
COMMIT;
