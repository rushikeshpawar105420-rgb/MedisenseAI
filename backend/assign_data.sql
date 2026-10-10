INSERT INTO doctor_patient_assignments (id, doctor_id, patient_id, assigned_at, is_active, created_at, updated_at)
VALUES
(gen_random_uuid(), 'aabe407d-8f01-450c-9ec3-13e7674d25cc', 'c2fe843c-f2e2-44f9-8151-18b4e6b72ec8', now(), true, now(), now()),
(gen_random_uuid(), 'aabe407d-8f01-450c-9ec3-13e7674d25cc', '5ae0a4f7-952d-4a77-8f13-033de32d0472', now(), true, now(), now()),
(gen_random_uuid(), 'aabe407d-8f01-450c-9ec3-13e7674d25cc', '53cbc0fe-4056-4fa9-8206-cbbb4c0b5360', now(), true, now(), now()),
(gen_random_uuid(), 'aabe407d-8f01-450c-9ec3-13e7674d25cc', 'ecba5702-9d72-4500-8985-072fea6f5681', now(), true, now(), now()),
(gen_random_uuid(), 'aabe407d-8f01-450c-9ec3-13e7674d25cc', '386bd354-3ffa-42df-9d18-212186d2bfbc', now(), true, now(), now()),
(gen_random_uuid(), 'aabe407d-8f01-450c-9ec3-13e7674d25cc', '2d48abe9-6a28-479d-886f-1894d53ac4df', now(), true, now(), now()),
(gen_random_uuid(), 'aabe407d-8f01-450c-9ec3-13e7674d25cc', '01b9bd2a-f918-4c23-8700-d91bf54f29db', now(), true, now(), now()),
(gen_random_uuid(), 'aabe407d-8f01-450c-9ec3-13e7674d25cc', '9d87a9f0-aa3e-4ac7-b1f0-0637cf89ad37', now(), true, now(), now()),
(gen_random_uuid(), 'aabe407d-8f01-450c-9ec3-13e7674d25cc', '670fad85-fa62-4012-aba7-dbecb1d01977', now(), true, now(), now()),
(gen_random_uuid(), 'aabe407d-8f01-450c-9ec3-13e7674d25cc', '8f4da73d-2e4f-46cb-8eb6-6d8443af39d9', now(), true, now(), now());

INSERT INTO nurse_ward_assignments (id, nurse_id, ward, assigned_at, is_active, created_at, updated_at)
VALUES
(gen_random_uuid(), '47bb0994-8a31-4752-8a96-981cc123445a', 'ICU-Replay', now(), true, now(), now());