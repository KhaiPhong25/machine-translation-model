# Coding Rules

## 1. Modular Architecture

- The project must be divided into independent modules based on features or business domains.
- Each module should contain its own:
  - API / Router
  - Service
  - Repository / Data Access
  - Schema / DTO
  - Model
  - Tests
- Avoid placing unrelated features in the same module.
- Shared utilities must be placed in a dedicated shared/common module.

Example:

```text
app/
├── auth/
├── users/
├── articles/
├── translations/
├── favorites/
├── history/
└── shared/
```

---

## 2. Module Communication

- Modules must not access another module's database tables or repositories directly.
- Cross-module communication must go through the target module's service layer.
- Direct cross-module database queries are prohibited.
- Business logic must not be implemented inside controllers/routes.
- Controllers/routes should only:
  - Receive requests
  - Validate input
  - Call services
  - Return responses

Correct:

```text
TranslationService
    ↓
ArticleService
    ↓
ArticleRepository
    ↓
Database
```

Incorrect:

```text
TranslationService
    ↓
Direct query to Article table
```

---

## 3. Service Layer Rules

- All business logic must be implemented in services.
- Services are the public interface of each module.
- Repositories are only responsible for database access.
- A service may call:
  - Its own repository
  - Another module's service
  - Shared utilities
- A service must not call another module's repository directly.

---

## 4. Database Access Rules

- Database queries must only exist inside repository/data-access layers.
- API routes/controllers must not execute database queries directly.
- Services must not contain raw cross-module database queries.
- Database transactions should be managed at the appropriate service/repository boundary.
- ORM models must not contain business logic that belongs to services.

---

## 5. Comments and Docstrings

- Technical documentation and code explanations must use English docstrings.
- Public classes, services, important functions, and complex logic should contain docstrings.
- Docstrings should explain:
  - Purpose
  - Parameters
  - Return value
  - Exceptions, if applicable
- Non-technical comments may be written in Vietnamese.
- Avoid unnecessary comments that only repeat what the code already says.

Example:

```python
def translate_article(article_id: int) -> str:
    """Translate an English article into Vietnamese.

    Args:
        article_id: The identifier of the article to translate.

    Returns:
        The translated Vietnamese content.

    Raises:
        ArticleNotFoundError: If the article does not exist.
    """
```

Vietnamese comments are acceptable for non-technical notes:

```python
# Tạm thời giữ logic này để phục vụ demo
```

---

## 6. Testing Requirements

A feature is considered successfully implemented only when all required tests are completed and passing.

Every feature must include:

- Unit Tests
- Integration Tests

### Unit Tests

- Test business logic in isolation.
- Mock external dependencies when appropriate.
- Cover:
  - Successful cases
  - Validation errors
  - Edge cases
  - Expected exceptions

### Integration Tests

- Test the interaction between modules/components.
- Test API + Service + Repository + Database flows where applicable.
- Test important cross-module service interactions.
- Test authentication/authorization where required.

---

## 7. Definition of Done for a Feature

A feature is considered **Done** only when:

- The implementation follows the modular architecture.
- Cross-module communication uses services.
- No prohibited cross-module database queries exist.
- Required English docstrings are included.
- Unit tests are implemented.
- Integration tests are implemented.
- All unit tests pass.
- All integration tests pass.
- Existing tests in the project still pass.
- The feature has no known critical or blocking bug.
- The code is ready for review and merge.

If any required test fails, the feature is **not Done**.

---

## 8. Pull Request Rules

Before creating or merging a Pull Request:

- Run all Unit Tests.
- Run all Integration Tests.
- Confirm all tests pass.
- Check that module boundaries are respected.
- Check that cross-module calls use services.
- Check that technical docstrings are written in English.
- Remove unused code and debug statements.
- Do not merge code with failing tests.

---

## 9. Naming and Structure

- Use clear and descriptive names.
- Class names should use `PascalCase`.
- Functions, variables, files, and modules should use `snake_case` in Python.
- Avoid generic names such as:
  - `data`
  - `temp`
  - `test1`
  - `function1`
- Keep files focused on a single responsibility.
- Split files when they contain unrelated responsibilities.

---

## 10. Main Principle

```text
Feature
  ↓
API / Router
  ↓
Service
  ↓
Repository
  ↓
Database
```

For cross-module communication:

```text
Module A Service
      ↓
Module B Service
      ↓
Module B Repository
      ↓
Database
```

Never:

```text
Module A
  ↓
Module B Repository / Module B Database Table
```

---

## 11. Final Rule

> A feature is only considered complete when it is correctly implemented, respects module boundaries, includes the required documentation, has both Unit Tests and Integration Tests, and passes the entire test suite.
