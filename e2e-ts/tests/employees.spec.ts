import { expect, test } from '@playwright/test';
import { resetEmployeeStore } from './helpers';

test.beforeEach(async ({ request }) => {
  await resetEmployeeStore(request);
});

test.describe('Employees API smoke tests', () => {
  test('GET /employees returns 200 and an array', async ({ request }) => {
    const response = await request.get('/employees');

    expect(response.status()).toBe(200);
    const body = await response.json();
    expect(Array.isArray(body)).toBe(true);
  });

  test('POST /employees creates an employee and GET /employees lists it', async ({
    request,
  }) => {
    const payload = {
      name: 'Ada Lovelace',
      email: 'ada@example.com',
      department: 'Engineering',
      role: 'Engineer',
      salary: 120000,
    };

    const createResponse = await request.post('/employees', {
      data: payload,
    });
    expect(createResponse.status()).toBe(201);
    const created = await createResponse.json();
    expect(created).toMatchObject(payload);
    expect(created.id).toBeDefined();

    const listResponse = await request.get('/employees');
    expect(listResponse.status()).toBe(200);
    const employees = await listResponse.json();
    expect(Array.isArray(employees)).toBe(true);
    expect(employees).toHaveLength(1);
    expect(employees[0].id).toBe(created.id);
  });
});
