import { APIRequestContext } from '@playwright/test';

export interface Employee {
  id: number;
  name: string;
  email: string;
  department: string;
  role: string;
  salary: number;
}

/**
 * The API uses an in-memory store with no bulk-clear endpoint.
 * Reset it by listing all employees and deleting each by id.
 */
export async function resetEmployeeStore(
  request: APIRequestContext,
): Promise<void> {
  const listResponse = await request.get('/employees');
  if (!listResponse.ok()) {
    throw new Error(
      `Failed to list employees for reset: ${listResponse.status()}`,
    );
  }
  const employees = (await listResponse.json()) as Employee[];
  for (const employee of employees) {
    const deleteResponse = await request.delete(`/employees/${employee.id}`);
    if (!deleteResponse.ok() && deleteResponse.status() !== 404) {
      throw new Error(
        `Failed to delete employee ${employee.id}: ${deleteResponse.status()}`,
      );
    }
  }
}
