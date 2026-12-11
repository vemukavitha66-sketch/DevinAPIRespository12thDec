import { APIRequestContext, APIResponse, expect, test } from '@playwright/test';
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

const REQUIRED_FIELDS: Array<keyof EmployeePayload> = [
  'name',
  'email',
  'department',
  'role',
  'salary',
];

// Fields constrained by strip_whitespace + min_length=1 + max_length=100.
const STRIPPED_STRING_FIELDS: Array<
  Extract<keyof EmployeePayload, 'name' | 'department' | 'role'>
> = ['name', 'department', 'role'];

interface ValidationError {
  type: string;
  loc: Array<string | number>;
  msg: string;
  [key: string]: unknown;
}

interface ValidationErrorBody {
  detail: ValidationError[];
}

let payloadCounter = 0;

function defaultPayload(): EmployeePayload {
  payloadCounter += 1;
  return {
    name: `Validation Employee ${payloadCounter}`,
    email: `validation.employee.${payloadCounter}@example.com`,
    department: 'Quality Assurance',
    role: 'Tester',
    salary: 60_000 + payloadCounter,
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

/**
 * Asserts a 422 response whose detail array contains at least one error
 * whose loc ends with `locEnding` (a field name, 'employee_id', or 'body').
 */
async function expectValidationError(
  response: APIResponse,
  locEnding: string,
): Promise<ValidationErrorBody> {
  expect(response.status()).toBe(422);
  const body = (await response.json()) as ValidationErrorBody;
  expect(Array.isArray(body.detail)).toBe(true);
  expect(body.detail.length).toBeGreaterThan(0);
  const locations = body.detail.map(
    (error) => error.loc[error.loc.length - 1],
  );
  expect(locations).toContain(locEnding);
  return body;
}

test.beforeEach(async ({ request }) => {
  await resetEmployeeStore(request);
});

test.describe('POST /employees validation', () => {
  for (const field of REQUIRED_FIELDS) {
    test(`returns 422 when the ${field} field is missing`, async ({
      request,
    }) => {
      const payload: Record<string, unknown> = { ...defaultPayload() };
      delete payload[field];

      const response = await request.post('/employees', { data: payload });
      await expectValidationError(response, field);
    });
  }

  test('returns 422 when no request body is sent', async ({ request }) => {
    const response = await request.post('/employees');
    const body = await expectValidationError(response, 'body');
    expect(body.detail[0].type).toBe('missing');
  });

  test('returns 422 reporting every required field for an empty object', async ({
    request,
  }) => {
    const response = await request.post('/employees', { data: {} });
    expect(response.status()).toBe(422);

    const body = (await response.json()) as ValidationErrorBody;
    const missingFields = body.detail
      .map((error) => error.loc[error.loc.length - 1])
      .sort();
    expect(missingFields).toEqual([...REQUIRED_FIELDS].sort());
    expect(body.detail.every((error) => error.type === 'missing')).toBe(true);
  });

  for (const field of STRIPPED_STRING_FIELDS) {
    for (const value of ['', '   ']) {
      test(`returns 422 for ${field} set to ${JSON.stringify(value)}`, async ({
        request,
      }) => {
        const response = await request.post('/employees', {
          data: { ...defaultPayload(), [field]: value },
        });
        await expectValidationError(response, field);
      });
    }

    test(`returns 422 for a 101-character ${field}`, async ({ request }) => {
      const response = await request.post('/employees', {
        data: { ...defaultPayload(), [field]: 'x'.repeat(101) },
      });
      await expectValidationError(response, field);
    });

    test(`returns 201 for a 100-character ${field}`, async ({ request }) => {
      const value = 'x'.repeat(100);
      const response = await request.post('/employees', {
        data: { ...defaultPayload(), [field]: value },
      });
      expect(response.status()).toBe(201);

      const created = (await response.json()) as Employee;
      expect(created[field]).toBe(value);
    });
  }

  test('strips surrounding whitespace from string fields', async ({
    request,
  }) => {
    const response = await request.post('/employees', {
      data: {
        ...defaultPayload(),
        name: '  Ada Lovelace  ',
        department: '\tEngineering\n',
        role: '  Mathematician ',
      },
    });
    expect(response.status()).toBe(201);

    const created = (await response.json()) as Employee;
    expect(created.name).toBe('Ada Lovelace');
    expect(created.department).toBe('Engineering');
    expect(created.role).toBe('Mathematician');
  });

  const invalidEmails = [
    'not-an-email',
    'bad email@example.com',
    '',
    'a@@b.com',
  ];
  for (const email of invalidEmails) {
    test(`returns 422 for invalid email ${JSON.stringify(email)}`, async ({
      request,
    }) => {
      const response = await request.post('/employees', {
        data: { ...defaultPayload(), email },
      });
      await expectValidationError(response, 'email');
    });
  }

  const invalidSalaries: Array<{ label: string; value: unknown }> = [
    { label: 'zero', value: 0 },
    { label: 'a negative number', value: -500 },
    { label: 'a non-numeric string', value: 'abc' },
  ];
  for (const { label, value } of invalidSalaries) {
    test(`returns 422 for ${label} salary`, async ({ request }) => {
      const response = await request.post('/employees', {
        data: { ...defaultPayload(), salary: value },
      });
      await expectValidationError(response, 'salary');
    });
  }

  test('coerces a numeric salary string to a number', async ({ request }) => {
    const response = await request.post('/employees', {
      data: { ...defaultPayload(), salary: '1234.5' },
    });
    expect(response.status()).toBe(201);

    const created = (await response.json()) as Employee;
    expect(typeof created.salary).toBe('number');
    expect(created.salary).toBe(1234.5);
  });

  test('ignores unknown extra fields', async ({ request }) => {
    const response = await request.post('/employees', {
      data: { ...defaultPayload(), nickname: 'Ace', lucky_number: 7 },
    });
    expect(response.status()).toBe(201);

    const created = (await response.json()) as Employee;
    expect(Object.keys(created).sort()).toEqual(EXPECTED_KEYS);
    expect('nickname' in created).toBe(false);
    expect('lucky_number' in created).toBe(false);
  });
});

test.describe('PATCH /employees/{id} validation', () => {
  const invalidPatches: Array<{
    field: keyof EmployeePayload;
    value: unknown;
    label: string;
  }> = [
    { field: 'name', value: '', label: 'an empty string' },
    { field: 'name', value: 'x'.repeat(101), label: 'a 101-character string' },
    { field: 'email', value: 'a@@b.com', label: 'an invalid email' },
    {
      field: 'department',
      value: '   ',
      label: 'a whitespace-only string',
    },
    { field: 'role', value: '', label: 'an empty string' },
    { field: 'salary', value: 0, label: 'zero' },
    { field: 'salary', value: -1, label: 'a negative number' },
    { field: 'salary', value: 'abc', label: 'a non-numeric string' },
  ];

  for (const { field, value, label } of invalidPatches) {
    test(`returns 422 and leaves the employee unchanged for ${field} set to ${label}`, async ({
      request,
    }) => {
      const created = await createEmployee(request);

      const response = await request.patch(`/employees/${created.id}`, {
        data: { [field]: value },
      });
      await expectValidationError(response, field);

      const getResponse = await request.get(`/employees/${created.id}`);
      const fetched = (await getResponse.json()) as Employee;
      expect(fetched).toEqual(created);
    });
  }

  test('treats an empty object as a 200 no-op', async ({ request }) => {
    const created = await createEmployee(request);

    const response = await request.patch(`/employees/${created.id}`, {
      data: {},
    });
    expect(response.status()).toBe(200);

    const updated = (await response.json()) as Employee;
    expect(updated).toEqual(created);
  });

  test('strips surrounding whitespace from updated strings', async ({
    request,
  }) => {
    const created = await createEmployee(request);

    const response = await request.patch(`/employees/${created.id}`, {
      data: { name: '  Katherine Johnson  ' },
    });
    expect(response.status()).toBe(200);

    const updated = (await response.json()) as Employee;
    expect(updated).toEqual({ ...created, name: 'Katherine Johnson' });
  });

  test('coerces a numeric salary string to a number', async ({ request }) => {
    const created = await createEmployee(request);

    const response = await request.patch(`/employees/${created.id}`, {
      data: { salary: '1234.5' },
    });
    expect(response.status()).toBe(200);

    const updated = (await response.json()) as Employee;
    expect(typeof updated.salary).toBe('number');
    expect(updated.salary).toBe(1234.5);
  });

  test('returns 404 for a missing id', async ({ request }) => {
    const response = await request.patch(`/employees/${MISSING_ID}`, {
      data: { name: 'Nobody' },
    });
    expect(response.status()).toBe(404);

    const body = await response.json();
    expect(body).toEqual({ detail: 'Employee not found' });
  });

  test('returns 422 for a non-integer id', async ({ request }) => {
    const response = await request.patch('/employees/abc', {
      data: { name: 'Nobody' },
    });
    await expectValidationError(response, 'employee_id');
  });
});

test.describe('Malformed request bodies', () => {
  // A Buffer is sent verbatim, so the body is genuinely unparseable JSON.
  test('POST /employees returns 422 with a JSON decode error for malformed JSON', async ({
    request,
  }) => {
    const response = await request.post('/employees', {
      data: Buffer.from('{not valid json'),
      headers: { 'content-type': 'application/json' },
    });
    expect(response.status()).toBe(422);

    const body = (await response.json()) as ValidationErrorBody;
    expect(Array.isArray(body.detail)).toBe(true);
    expect(body.detail.length).toBeGreaterThan(0);
    expect(body.detail[0].type).toBe('json_invalid');
    expect(body.detail[0].loc[0]).toBe('body');
  });

  // Playwright JSON-encodes string `data` when the content-type is
  // application/json, so the API actually receives the valid JSON string
  // '"{not valid json"' and rejects it as a non-object body.
  test('POST /employees returns 422 for a JSON body that is not an object', async ({
    request,
  }) => {
    const response = await request.post('/employees', {
      data: '{not valid json',
      headers: { 'content-type': 'application/json' },
    });
    expect(response.status()).toBe(422);

    const body = (await response.json()) as ValidationErrorBody;
    expect(Array.isArray(body.detail)).toBe(true);
    expect(body.detail.length).toBeGreaterThan(0);
    expect(body.detail[0].type).toBe('model_attributes_type');
    expect(body.detail[0].loc).toEqual(['body']);
  });
});

test.describe('Routing and method errors', () => {
  test('GET /employees/{id} returns 404 for a missing id', async ({
    request,
  }) => {
    const response = await request.get(`/employees/${MISSING_ID}`);
    expect(response.status()).toBe(404);

    const body = await response.json();
    expect(body).toEqual({ detail: 'Employee not found' });
  });

  test('GET /employees/abc returns 422 for a non-integer id', async ({
    request,
  }) => {
    const response = await request.get('/employees/abc');
    await expectValidationError(response, 'employee_id');
  });

  test('GET /nonexistent returns 404 for an unknown route', async ({
    request,
  }) => {
    const response = await request.get('/nonexistent');
    expect(response.status()).toBe(404);

    const body = await response.json();
    expect(body).toEqual({ detail: 'Not Found' });
  });

  test('POST /employees/1 returns 405', async ({ request }) => {
    const response = await request.post('/employees/1', {
      data: defaultPayload(),
    });
    expect(response.status()).toBe(405);
  });

  test('PUT /employees returns 405', async ({ request }) => {
    const response = await request.put('/employees', {
      data: defaultPayload(),
    });
    expect(response.status()).toBe(405);
  });
});
