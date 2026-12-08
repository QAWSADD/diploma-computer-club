-- Q1. Прецедент: басталу уақыты мен ұзақтығы бойынша бос компьютер таңдау.
-- Параметрлер берілмесе, 07.12.2026 18:00-19:00 аралығы қолданылады.
WITH slot(starts_at, duration_minutes) AS (
    VALUES (COALESCE(:starts_at, '2026-12-07 18:00:00'), COALESCE(:duration_minutes, 60))
)
SELECT c.id, c.code, h.name AS hall, t.rate_per_minute,
       t.rate_per_minute * slot.duration_minutes AS total_kzt
FROM computers c
JOIN halls h ON h.id=c.hall_id
JOIN tariffs t ON t.id=c.tariff_id
CROSS JOIN slot
WHERE c.is_active=1 AND NOT EXISTS (
    SELECT 1 FROM bookings b WHERE b.computer_id=c.id AND b.status='confirmed'
      AND b.starts_at < datetime(slot.starts_at, '+' || slot.duration_minutes || ' minutes')
      AND slot.starts_at < datetime(b.starts_at, '+' || b.duration_minutes || ' minutes')
)
ORDER BY c.code;

-- Q2. Прецедент: клиент 1 өзінің брондауларын қарайды (user_id сервердегі сессиядан).
SELECT b.id, c.code, b.starts_at, b.duration_minutes, b.total_kzt, b.status
FROM bookings b JOIN computers c ON c.id=b.computer_id
WHERE b.user_id=1 ORDER BY b.starts_at;

-- Q3. Прецедент: әкімші залдар бойынша брондау санын қарайды (GROUP BY).
SELECT h.name, COUNT(b.id) AS confirmed_count
FROM halls h
LEFT JOIN computers c ON c.hall_id=h.id
LEFT JOIN bookings b ON b.computer_id=c.id AND b.status='confirmed'
GROUP BY h.id,h.name ORDER BY h.id;

-- Q4. Прецедент: оператор расталған, бірақ әлі төленбеген брондауларды қарайды.
SELECT b.id, u.full_name, p.status AS payment_status, b.total_kzt
FROM bookings b JOIN users u ON u.id=b.user_id
LEFT JOIN payments p ON p.booking_id=b.id
WHERE b.status='confirmed' AND (p.id IS NULL OR p.status='pending') ORDER BY b.id;

-- Q5. Прецедент: әкімші пайдаланушылардың рөлдерін тексереді (M:N аралық кесте).
SELECT u.id,u.full_name,r.name AS role
FROM users u JOIN user_roles ur ON ur.user_id=u.id JOIN roles r ON r.id=ur.role_id
ORDER BY u.id,r.name;

-- Q6. Прецедент: хабарлама қызметі жіберілмеген email хабарламаларын алады.
SELECT n.id,u.email,n.message,n.status
FROM notifications n JOIN bookings b ON b.id=n.booking_id JOIN users u ON u.id=b.user_id
WHERE n.status IN ('queued','failed') ORDER BY n.id;
