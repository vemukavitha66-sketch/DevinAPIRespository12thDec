import { APIRequestContext, expect, test } from '@playwright/test';
import { Employee, resetEmployeeStore } from './helpers';

type EmployeePayload = Omit<Employee, 'id'>;

// The store's id counter is never reset, so a very large id is used for 404
// cases instead of guessing an unused absolute id.
const MISSING_ID = 999_999_999;

const EXPECTED_KEYS = [
  'department',
  'email',
  'id',
  'name',
  'role',
  'salary',
];

let payloadCounter = 0;

function defaultPayload(): EmployeePayload {
  payloadCounter += 1;
  return {
    name: `CRUD Employee ${payloadCounter}`,
    email: `crud.employee.${payloadCounter}@example.com`,
    department: 'Engineering',
    role: 'Engineer',
    salary: 50_000 + payloadCounter,
  };
}

async function createEmployee(
  request: APIRequestContext,
  overrides: Partial<EmployeePayload> = {},
): Promise<Employee> {
  const payload: EmployeePayload = { ...defaultPayload(), ...overrides };
  const response = await request.post('/employees', { data: payload });
  expect(response.status()).toBe(201);
  return (await response.json()) as Employee;
}

test.beforeEach(async ({ request }) => {
  await resetEmployeeStore(request);
});

test.describe('POST /employees', () => {
  test('returns 201 with the exact key set, an integer id, and echoes the sent fields', async ({
    request,
  }) => {
    const payload: EmployeePayload = {
      name: 'Grace Hopper',
      email: 'grace.hopper@example.com',
      department: 'Compiler Team',
      role: 'Staff Engineer',
      salary: 145_000,
    };

    const response = await request.post('/employees', { data: payload });
    expect(response.status()).toBe(201);

    const created = (await response.json()) as Employee;
    expect(Object.keys(created).sort()).toEqual(EXPECTED_KEYS);
    expect(Number.isInteger(created.id)).toBe(true);
    expect(created).toMatchObject(payload);
  });

  test('assigns incrementing ids to sequential creates', async ({
    request,
  }) => {
    const first = await createEmployee(request);
    const second = await createEmployee(request);

    expect(second.id).toBe(first.id + 1);
  });
});

test.describe('GET /employees/{id}', () => {
  test('returns the exact created employee', async ({ request }) => {
    const created = await createEmployee(request);

    const response = await request.get(`/employees/${created.id}`);
    expect(response.status()).toBe(200);

    const fetched = (await response.json()) as Employee;
    expect(fetched).toEqual(created);
  });

  test('returns 404 with a detail message for a missing id', async ({
    request,
  }) => {
    const response = await request.get(`/employees/${MISSING_ID}`);
    expect(response.status()).toBe(404);

    const body = await response.json();
    expect(body).toEqual({ detail: 'Employee not found' });
  });
});

test.describe('GET /employees', () => {
  test('returns exactly the created employees', async ({ request }) => {
    const first = await createEmployee(request);
    const second = await createEmployee(request);

    const response = await request.get('/employees');
    expect(response.status()).toBe(200);

    const employees = (await response.json()) as Employee[];
    expect(employees).toHaveLength(2);
    expect(employees).toEqual(expect.arrayContaining([first, second]));
  });

  test('returns an empty array when the store is empty', async ({
    request,
  }) => {
    const response = await request.get('/employees');
    expect(response.status()).toBe(200);

    const employees = await response.json();
    expect(employees).toEqual([]);
  });
});

test.describe('PATCH /employees/{id}', () => {
  test('updates only the sent fields and preserves the rest', async ({
    request,
  }) => {
    const created = await createEmployee(request);

    const response = await request.patch(`/employees/${created.id}`, {
      data: { salary: 88_500 },
    });
    expect(response.status()).toBe(200);

    const updated = (await response.json()) as Employee;
    expect(updated).toEqual({ ...created, salary: 88_500 });
  });

  const updatableFields: Array<{
    field: keyof EmployeePayload;
    value: string | number;
  }> = [
    { field: 'name', value: 'Renamed Employee' },
    { field: 'email', value: 'renamed.employee@example.com' },
    { field: 'department', value: 'Product' },
    { field: 'role', value: 'Manager' },
    { field: 'salary', value: 123_456 },
  ];

  for (const { field, value } of updatableFields) {
    test(`updates the ${field} field individually`, async ({ request }) => {
      const payload = defaultPayload();
      const created = await createEmployee(request, payload);

      const response = await request.patch(`/employees/${created.id}`, {
        data: { [field]: value },
      });
      expect(response.status()).toBe(200);

      const updated = (await response.json()) as Employee;
      expect(updated.id).toBe(created.id);
      expect(updated[field]).toBe(value);
      for (const other of Object.keys(payload) as Array<
        keyof EmployeePayload
      >) {
        if (other !== field) {
          expect(updated[other]).toBe(payload[other]);
        }
      }
    });
  }

  test('returns 404 for a missing id', async ({ request }) => {
    const response = await request.patch(`/employees/${MISSING_ID}`, {
      data: { name: 'Nobody' },
    });
    expect(response.status()).toBe(404);

    const body = await response.json();
    expect(body).toEqual({ detail: 'Employee not found' });
  });
});

test.describe('DELETE /employees/{id}', () => {
  test('returns 204 with an empty body and removes the employee', async ({
    request,
  }) => {
    const created = await createEmployee(request);

    const deleteResponse = await request.delete(`/employees/${created.id}`);
    expect(deleteResponse.status()).toBe(204);
    expect(await deleteResponse.text()).toBe('');

    const getResponse = await request.get(`/employees/${created.id}`);
    expect(getResponse.status()).toBe(404);
  });

  test('returns 404 for a missing id', async ({ request }) => {
    const response = await request.delete(`/employees/${MISSING_ID}`);
    expect(response.status()).toBe(404);

    const body = await response.json();
    expect(body).toEqual({ detail: 'Employee not found' });
  });

  test('returns 404 when deleting the same id twice', async ({ request }) => {
    const created = await createEmployee(request);

    const firstDelete = await request.delete(`/employees/${created.id}`);
    expect(firstDelete.status()).toBe(204);

    const secondDelete = await request.delete(`/employees/${created.id}`);
    expect(secondDelete.status()).toBe(404);
  });
});
