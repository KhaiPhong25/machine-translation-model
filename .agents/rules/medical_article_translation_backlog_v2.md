# PRODUCT BACKLOG
## English–Vietnamese Medical & Health Article Translation Web Application

> **Project:** Transformer-Based NLP Application  
> **NLP Task:** Machine Translation  
> **Translation Direction:** English → Vietnamese  
> **Domain:** Health, Medicine, Medical & Scientific Articles  
> **Important product rule:** End users **cannot upload documents or articles**. Users can only view and translate articles that are already available in the website's article database/content source.

---

# 1. Product Vision

The system is a web application that provides English health, medical, and scientific articles for users to read and translate into Vietnamese using the project's Transformer-based translation model.

The main user flow is:

```text
Home
  ↓
Browse available medical/health articles
  ↓
Choose an article
  ↓
View article detail
  ↓
Translate English article → Vietnamese
  ↓
View translation
  ↓
Save translation history automatically
  ↓
Favorite article / Export translation to PDF
```

Users do **not** upload their own PDF, Word document, or article.

---

# 2. Main Business Rules

1. Articles shown on the website come from data already available to the system.
2. End users cannot create or upload articles.
3. The homepage displays health and medical articles.
4. Users can select an article to view its details.
5. English articles can be translated into Vietnamese using the project's Transformer model.
6. Translation history is associated with the logged-in user.
7. Users can save articles to Favorites.
8. Users can export a translated article to PDF.
9. The original article must remain unchanged when it is translated.
10. A translation is stored separately from the original article.

---

# 3. Roles

## Guest

A visitor who has not logged in.

Recommended permissions:

- View homepage.
- Browse available articles.
- Search articles.
- View article details.
- Register.
- Log in.

## User

A registered and authenticated user.

Permissions:

- All Guest permissions.
- Translate an article.
- View translation results.
- Save/view translation history.
- Add/remove Favorites.
- Export translated articles to PDF.
- Manage personal profile.

## Admin

A system administrator.

Permissions:

- Manage users.
- Manage articles available on the website.
- Add/update/remove article data.
- Manage article categories.
- Review system-level information.

---

# 4. Epic Overview

| Epic ID | Epic | Description |
|---|---|---|
| EPIC-01 | Authentication | Register, login, logout and password management |
| EPIC-02 | Home Page | Display health and medical articles on the homepage |
| EPIC-03 | Article Browsing | Browse and view articles already available in the system |
| EPIC-04 | Search & Filter | Search/filter health and medical articles |
| EPIC-05 | Translation | Translate selected English articles to Vietnamese |
| EPIC-06 | Translation History | Save and manage previous translations |
| EPIC-07 | Favorites | Save favorite articles |
| EPIC-08 | PDF Export | Export Vietnamese translation to PDF |
| EPIC-09 | User Profile | Manage personal account information |
| EPIC-10 | Transformer Model | Train/fine-tune, evaluate and integrate the translation model |
| EPIC-11 | Admin & Article Management | Manage article content and users |
| EPIC-12 | Security & Reliability | Authorization, validation and error handling |

---

# 5. Product Backlog

# EPIC-01 — Authentication

## AUTH-01 — User Registration

**User Story**

As a guest, I want to create an account so that I can translate articles and save my personal data.

**Priority:** Must Have

### Acceptance Criteria

#### AC1 — Successful registration

**Given** the guest is on the registration page  
**When** valid required information is entered and submitted  
**Then** the system creates a new user account.

#### AC2 — Required information

**Given** one or more required fields are empty  
**When** the form is submitted  
**Then** the account is not created and validation messages are displayed.

#### AC3 — Invalid email

**Given** the entered email does not have a valid format  
**When** the registration form is submitted  
**Then** the system rejects the form and displays an email validation message.

#### AC4 — Duplicate email

**Given** an account already exists with the entered email  
**When** registration is submitted  
**Then** the system does not create another account with the same email.

#### AC5 — Password confirmation

**Given** the password confirmation is different from the password  
**When** registration is submitted  
**Then** the system rejects the registration.

#### AC6 — Password policy

**Given** the entered password does not satisfy the configured password requirements  
**When** the form is submitted  
**Then** the user is informed of the password requirements.

---

## AUTH-02 — User Login

**User Story**

As a registered user, I want to log in so that I can use translation and personal features.

**Priority:** Must Have

### Acceptance Criteria

#### AC1

**Given** the user enters valid credentials  
**When** Login is selected  
**Then** the system authenticates the user successfully.

#### AC2

**Given** the email or password is incorrect  
**When** Login is selected  
**Then** the system rejects the login and shows an appropriate error message.

#### AC3

**Given** the user is successfully authenticated  
**When** login completes  
**Then** the application identifies the active user for history, favorites and other personal functions.

---

## AUTH-03 — Logout

**User Story**

As a user, I want to log out so that my account remains secure.

**Priority:** Must Have

### Acceptance Criteria

- A logged-in user can select Logout.
- The active session is terminated.
- Protected pages require authentication again after logout.

---

## AUTH-04 — Forgot Password

**User Story**

As a user, I want to reset my password if I forget it.

**Priority:** Should Have

### Acceptance Criteria

- The user can request password recovery using their account email.
- A valid reset flow allows the user to set a new password.
- Invalid or expired reset requests are rejected.
- The new password must satisfy the configured password policy.

---

# EPIC-02 — Home Page

## HOME-01 — Display Medical and Health Articles

**User Story**

As a visitor, I want the homepage to display medical and health articles so that I can quickly choose something to read.

**Priority:** Must Have

### Acceptance Criteria

#### AC1 — Article display

**Given** articles are available in the system  
**When** the homepage loads  
**Then** the website displays health, medical or scientific articles.

#### AC2 — Article card information

Each article card should display available information such as:

- Article title
- Cover/thumbnail image, if available
- Short description or abstract preview
- Category
- Author/source, if available
- Publication date, if available

#### AC3 — Open article

**Given** an article is displayed on the homepage  
**When** the user selects the article  
**Then** the system opens the Article Detail page.

#### AC4 — Empty state

**Given** no article is currently available  
**When** the homepage loads  
**Then** the system displays an appropriate empty-state message.

---

## HOME-02 — Display Featured Articles

**User Story**

As a visitor, I want to see highlighted articles so that I can discover relevant content quickly.

**Priority:** Should Have

### Acceptance Criteria

- The homepage may contain a Featured Articles section.
- Only articles marked or selected as featured are displayed in this section.
- Selecting a featured article opens its detail page.

---

## HOME-03 — Display Latest Articles

**User Story**

As a visitor, I want to see newly available articles.

**Priority:** Should Have

### Acceptance Criteria

- The homepage contains a Latest Articles section or equivalent ordering.
- Articles are ordered using the configured publication/addition date.
- Selecting an item opens the article detail page.

---

## HOME-04 — Article Categories on Homepage

**User Story**

As a visitor, I want to browse articles by medical/health category.

**Priority:** Should Have

### Acceptance Criteria

- Available categories can be displayed on the homepage.
- Selecting a category opens or filters the corresponding article list.
- Only articles belonging to the selected category are shown after filtering.

Possible categories may include:

- General Health
- Medicine
- Nutrition
- Cardiovascular Health
- Neurology
- Oncology
- Public Health
- Medical Research

The final category list depends on the article dataset used by the project.

---

# EPIC-03 — Article Browsing

## ARTICLE-01 — View Article List

**User Story**

As a visitor, I want to browse articles available on the website.

**Priority:** Must Have

### Acceptance Criteria

- The system provides an article listing page.
- The list contains only articles available in the system's article data.
- Each list item provides enough information to identify the article.
- Selecting an article opens its detail page.

---

## ARTICLE-02 — View Article Detail

**User Story**

As a visitor, I want to open an article and read its information.

**Priority:** Must Have

### Acceptance Criteria

#### AC1

**Given** a valid article exists  
**When** the user opens its detail page  
**Then** the system displays the article information available in the database.

#### AC2

Where available, the page displays:

- Title
- Author(s)
- Source
- Publication date
- Category
- Abstract
- Main English content
- Reference/source URL

#### AC3

**Given** the requested article does not exist  
**When** its detail URL is opened  
**Then** the system returns a Not Found state.

---

## ARTICLE-03 — Original Article Is Read-Only for Users

**User Story**

As the system owner, I want users to read but not modify the source article.

**Priority:** Must Have

### Acceptance Criteria

- Normal users cannot modify article title.
- Normal users cannot modify article abstract.
- Normal users cannot modify article content.
- Normal users cannot delete articles.
- Translation actions do not overwrite the original article.

---

## ARTICLE-04 — No User Upload

**User Story**

As the system owner, I want articles to come from managed system data rather than end-user uploads.

**Priority:** Must Have

### Acceptance Criteria

#### AC1

There is no end-user feature for uploading:

- PDF files
- Word files
- Text files
- User-created article files

#### AC2

Normal users cannot create arbitrary new source articles.

#### AC3

The translation workflow starts from an article already stored or available in the website's article data.

---

## ARTICLE-05 — Article Pagination

**User Story**

As a visitor, I want articles to be paginated so that the page remains manageable when many articles exist.

**Priority:** Should Have

### Acceptance Criteria

- The article list supports pagination or an equivalent incremental loading mechanism.
- Moving between pages does not change the selected search/filter criteria unexpectedly.
- Invalid page values are handled safely.

---

# EPIC-04 — Search & Filter

## SEARCH-01 — Search Articles

**User Story**

As a user, I want to search health and medical articles by keyword.

**Priority:** Must Have

### Acceptance Criteria

#### AC1

**Given** the user enters a keyword  
**When** Search is performed  
**Then** the system returns matching available articles.

#### AC2

Search can use one or more configured fields such as:

- Title
- Abstract
- Author
- Category

#### AC3

**Given** no article matches the query  
**When** search completes  
**Then** the system displays a “No results found” state.

---

## SEARCH-02 — Filter Articles by Category

**User Story**

As a user, I want to filter articles by medical topic.

**Priority:** Should Have

### Acceptance Criteria

- The user can select an available category.
- Only articles in the selected category are displayed.
- The filter can be cleared.

---

## SEARCH-03 — Sort Articles

**User Story**

As a user, I want to change the article ordering.

**Priority:** Could Have

### Acceptance Criteria

The user may sort by supported fields such as:

- Newest first
- Oldest first
- Title

The result must follow the selected sort option.

---

# EPIC-05 — Translation

## TRANS-01 — Translate Selected Article

**User Story**

As a logged-in user, I want to translate an English medical/scientific article into Vietnamese.

**Priority:** Must Have

### Acceptance Criteria

#### AC1 — Translation action

**Given** the user is viewing an English article  
**And** the user is logged in  
**When** the user selects Translate  
**Then** the article's English content is sent to the project's translation service.

#### AC2 — Model usage

**Given** a valid translation request  
**When** translation is processed  
**Then** the system uses the project's Transformer-based English → Vietnamese translation model.

#### AC3 — Result

**Given** translation succeeds  
**When** processing completes  
**Then** the Vietnamese translation is displayed.

#### AC4 — Preserve source

The original English article remains unchanged after translation.

#### AC5 — Loading state

While the translation is being processed, the interface displays a loading/processing state.

#### AC6 — Failure handling

If the translation service fails, the system displays an error and does not create a false successful translation record.

---

## TRANS-02 — Translate Long Article Content

**User Story**

As a user, I want long medical articles to be translated even when they exceed the model's input length.

**Priority:** Must Have

### Acceptance Criteria

#### AC1

**Given** article content exceeds the model input limit  
**When** translation starts  
**Then** the backend divides the article into processable text segments.

#### AC2

All segments preserve their original order.

#### AC3

Each required segment is processed by the translation pipeline.

#### AC4

The translated segments are combined in the correct order.

#### AC5

No article segment may be silently discarded.

#### AC6

If a segment fails, the system must report a translation failure or partial-processing condition according to the implementation policy.

---

## TRANS-03 — View English and Vietnamese Content

**User Story**

As a user, I want to compare the original English article with the Vietnamese translation.

**Priority:** Must Have

### Acceptance Criteria

- The English source content remains accessible.
- The Vietnamese translation is displayed clearly.
- Source and translated content are visually distinguishable.
- Long content can be scrolled/read without losing access to the translation controls.

---

## TRANS-04 — Copy Vietnamese Translation

**User Story**

As a user, I want to copy the Vietnamese translation.

**Priority:** Should Have

### Acceptance Criteria

- A Copy action is available for the translated content.
- Selecting Copy places the translated text in the clipboard when supported.
- The interface displays success feedback.

---

## TRANS-05 — Reuse Existing Translation

**User Story**

As the system, I want to avoid unnecessary repeated model processing when an appropriate translation is already available.

**Priority:** Could Have

### Acceptance Criteria

- The system may detect an existing valid translation for the same article and model/version.
- If reuse is enabled, the stored translation can be displayed without running duplicate inference.
- The system must not return a translation belonging to a different article.

---

# EPIC-06 — Translation History

## HIST-01 — Save Translation History Automatically

**User Story**

As a user, I want successful translations to appear in my history.

**Priority:** Must Have

### Acceptance Criteria

#### AC1

**Given** a logged-in user successfully translates an article  
**When** translation completes  
**Then** a history record is created or associated with that user.

#### AC2

A history entry stores or references at minimum:

- User
- Article
- Vietnamese translation
- Translation timestamp

#### AC3

The original article remains stored separately from the user history.

#### AC4

Failed translations are not recorded as successful translations.

---

## HIST-02 — View Translation History

**User Story**

As a user, I want to see articles I translated previously.

**Priority:** Must Have

### Acceptance Criteria

- A Translation History page is available to authenticated users.
- Only the current user's history is displayed.
- Each history item identifies the translated article.
- Each item displays the translation date/time or equivalent.
- Newest records are displayed first by default.

---

## HIST-03 — View Translation History Detail

**User Story**

As a user, I want to reopen a previous translated article.

**Priority:** Must Have

### Acceptance Criteria

- Selecting a history item opens its details.
- The related source article is identified.
- The saved Vietnamese translation is displayed.
- The translation date is displayed.

---

## HIST-04 — Delete History Record

**User Story**

As a user, I want to remove an item from my personal translation history.

**Priority:** Should Have

### Acceptance Criteria

#### AC1

**Given** the record belongs to the current user  
**When** deletion is confirmed  
**Then** the user's history record is removed.

#### AC2

Deleting a history record does **not** delete the original article from the website.

#### AC3

A user cannot delete another user's history record.

---

## HIST-05 — Search Translation History

**User Story**

As a user, I want to search my translation history by article title.

**Priority:** Should Have

### Acceptance Criteria

- Search only operates on the authenticated user's history.
- Matching history records are returned.
- An empty state is displayed when no records match.

---

# EPIC-07 — Favorites

## FAV-01 — Add Article to Favorites

**User Story**

As a user, I want to save an interesting medical article to my Favorites.

**Priority:** Must Have

### Acceptance Criteria

#### AC1

**Given** the user is logged in  
**When** Add to Favorites is selected for an article  
**Then** that article is associated with the user's Favorites.

#### AC2

The same article cannot appear multiple times in the same user's Favorites.

#### AC3

Favorite status remains after the user logs out and logs in again.

---

## FAV-02 — Remove Article from Favorites

**User Story**

As a user, I want to remove an article from Favorites.

**Priority:** Must Have

### Acceptance Criteria

- The user can remove an article from their Favorites.
- Removing a favorite does not delete the source article.
- Removing a favorite does not delete translation history.
- A user cannot modify another user's Favorites.

---

## FAV-03 — View Favorite Articles

**User Story**

As a user, I want to see all articles I have saved.

**Priority:** Must Have

### Acceptance Criteria

- A Favorites page is available.
- Only the current user's favorite articles are displayed.
- Each favorite item identifies the article.
- Selecting the item opens the article detail page.
- The favorite can be removed from the page.

---

## FAV-04 — Favorite from Homepage or Article Detail

**User Story**

As a user, I want to favorite an article while browsing.

**Priority:** Should Have

### Acceptance Criteria

- Favorite action may be available on article cards and/or the detail page.
- The displayed favorite state matches the user's saved state.
- Adding/removing a favorite updates the interface after success.

---

# EPIC-08 — PDF Export

## PDF-01 — Export Vietnamese Translation to PDF

**User Story**

As a user, I want to export a translated medical article as a PDF.

**Priority:** Must Have

### Acceptance Criteria

#### AC1

**Given** a successful Vietnamese translation exists  
**When** the user selects Export PDF  
**Then** the system generates a PDF file.

#### AC2

The PDF contains the Vietnamese translation.

#### AC3

Vietnamese Unicode characters render correctly.

#### AC4

Paragraphs remain readable and appropriately separated.

#### AC5

The user can download the generated PDF.

#### AC6

Generating a PDF does not modify the original source article.

---

## PDF-02 — Include Article Information

**User Story**

As a user, I want the PDF to identify the article being translated.

**Priority:** Should Have

### Acceptance Criteria

Where available, the exported PDF includes:

- Article title
- Author/source
- Translation date
- Vietnamese translated content

---

## PDF-03 — Export Bilingual PDF

**User Story**

As a user, I want the option to export both English and Vietnamese content.

**Priority:** Could Have

### Acceptance Criteria

- The user can choose Vietnamese-only export.
- The user can choose bilingual English + Vietnamese export.
- The generated PDF follows the selected option.

---

# EPIC-09 — User Profile

## USER-01 — View Profile

**User Story**

As a user, I want to view my account information.

**Priority:** Should Have

### Acceptance Criteria

- The current user's profile information is displayed.
- Private profile data is not exposed to other normal users.

---

## USER-02 — Update Profile

**User Story**

As a user, I want to update allowed profile information.

**Priority:** Should Have

### Acceptance Criteria

- Authenticated users can update supported personal fields.
- Invalid information is rejected.
- Successful updates are persisted.

---

## USER-03 — Change Password

**User Story**

As a user, I want to change my account password.

**Priority:** Should Have

### Acceptance Criteria

- The current password is verified.
- The new password satisfies the password policy.
- Password confirmation must match.
- The updated password is used for future authentication.

---

# EPIC-10 — Transformer Translation Model

## MODEL-01 — Select Transformer-Based Model

**User Story**

As a project team, we need a Transformer-based model for English-to-Vietnamese translation.

**Priority:** Must Have

### Acceptance Criteria

- The selected model is based on Transformer architecture.
- The model can perform or be fine-tuned for English → Vietnamese translation.
- The selected architecture/model is documented in the report.

---

## MODEL-02 — Prepare English–Vietnamese Dataset

**User Story**

As a project team, we need an English–Vietnamese parallel dataset for training/fine-tuning.

**Priority:** Must Have

### Acceptance Criteria

- The dataset contains aligned English–Vietnamese text pairs.
- Dataset source is documented.
- Dataset characteristics are documented.
- Required preprocessing is documented.
- The dataset can be divided into Train, Validation and Test sets.

---

## MODEL-03 — Train/Fine-Tune Model

**User Story**

As a project team, we want to train or fine-tune the selected translation model.

**Priority:** Must Have

### Acceptance Criteria

- Training/fine-tuning uses the selected dataset.
- Training configuration is recorded.
- Final model weights/checkpoints are saved.
- The trained model can perform English → Vietnamese inference.

---

## MODEL-04 — Train/Validation/Test Split

**User Story**

As a project team, we need separate data splits to evaluate the model properly.

**Priority:** Must Have

### Acceptance Criteria

- Data is split into Train, Validation and Test sets.
- Split proportions or counts are documented.
- Test data is not used to train the model.
- The split is described in the report.

---

## MODEL-05 — Evaluate Translation Quality

**User Story**

As a project team, we want to measure translation quality using appropriate evaluation metrics.

**Priority:** Must Have

### Acceptance Criteria

- At least one appropriate machine translation metric is used.
- Evaluation is performed on the designated evaluation/test set.
- Metric results are recorded.
- Evaluation procedure and results are included in the report.

Possible metrics may include:

- BLEU
- chrF
- Other justified machine translation metrics

---

## MODEL-06 — Translation API

**User Story**

As the web backend, I need a translation API so that article content can be sent to the trained model.

**Priority:** Must Have

### Acceptance Criteria

#### AC1

**Given** a valid translation request containing supported English article text  
**When** the model processes the request  
**Then** the API returns Vietnamese translated content.

#### AC2

Invalid requests return an appropriate client error.

#### AC3

Model/service failures return an appropriate server error.

#### AC4

The API must not expose internal stack traces, credentials or sensitive server information.

---

## MODEL-07 — Long Article Chunking

**User Story**

As the translation service, I need to process articles longer than the model context/input limit.

**Priority:** Must Have

### Acceptance Criteria

- Long content is split using a documented strategy.
- Text order is preserved.
- All required chunks are translated.
- Translated chunks are merged correctly.
- No content is silently omitted.

---

## MODEL-08 — Model Version Tracking

**User Story**

As a project team, we want to know which model generated a stored translation.

**Priority:** Could Have

### Acceptance Criteria

- A translation may store the model/version identifier used for inference.
- Updating the deployed model does not corrupt older stored translations.
- Model/version information is available for technical debugging when required.

---

# EPIC-11 — Admin & Article Management

## ADMIN-01 — Admin Authorization

**User Story**

As an admin, I want administrative pages to be protected from normal users.

**Priority:** Must Have

### Acceptance Criteria

- Admin functionality requires authentication.
- Only authorized admin accounts can access admin pages.
- Normal users are denied access.

---

## ADMIN-02 — View Article Management List

**User Story**

As an admin, I want to see articles currently available on the website.

**Priority:** Must Have

### Acceptance Criteria

- Admin can view the managed article list.
- Each record identifies the article.
- Admin can open an article management detail page.

---

## ADMIN-03 — Add Article

**User Story**

As an admin, I want to add an article to the website's available article data.

**Priority:** Should Have

### Acceptance Criteria

- Admin can enter the configured required article information.
- Required fields are validated.
- A successfully created article becomes available according to its publishing/status configuration.
- Normal users cannot use this function.

> This is an **admin data-management feature**, not an end-user document upload feature.

---

## ADMIN-04 — Edit Article

**User Story**

As an admin, I want to correct or update article information.

**Priority:** Should Have

### Acceptance Criteria

- Admin can edit supported article fields.
- Invalid updates are rejected.
- Successful updates are reflected on the public article page.
- Existing user Favorites continue to reference the correct article.

---

## ADMIN-05 — Remove/Hide Article

**User Story**

As an admin, I want to remove or hide an article that should no longer be displayed.

**Priority:** Should Have

### Acceptance Criteria

- Admin can perform the configured remove/hide action.
- Hidden/unpublished articles do not appear in normal public browsing.
- The system handles existing history/favorite references according to the selected data-retention policy.

---

## ADMIN-06 — Manage Article Categories

**User Story**

As an admin, I want to manage medical article categories.

**Priority:** Could Have

### Acceptance Criteria

- Admin can create supported categories.
- Admin can update category names.
- Articles can be assigned to categories.
- Deleting a category must not silently delete articles.

---

## ADMIN-07 — View Users

**User Story**

As an admin, I want to view registered users.

**Priority:** Could Have

### Acceptance Criteria

- Admin can view registered account records.
- Passwords/password hashes are never shown as normal profile data.
- Normal users cannot access this function.

---

# EPIC-12 — Security & Reliability

## SEC-01 — Secure Password Storage

**User Story**

As a user, I want my password to be stored securely.

**Priority:** Must Have

### Acceptance Criteria

- Plain-text passwords are never stored.
- Passwords use an appropriate one-way password hashing mechanism.
- Password hashes are never returned through normal API responses.

---

## SEC-02 — Protect User History

**User Story**

As a user, I want my translation history to remain private.

**Priority:** Must Have

### Acceptance Criteria

- History queries are scoped to the authenticated user.
- A user cannot retrieve another user's private history by changing an ID.
- A user cannot delete another user's history.

---

## SEC-03 — Protect Favorites

**User Story**

As a user, I want only myself to manage my Favorites.

**Priority:** Must Have

### Acceptance Criteria

- Favorite queries are scoped to the authenticated user.
- A user cannot add/remove another user's favorite relationship.
- Unauthorized requests are rejected.

---

## SEC-04 — Translation Input Validation

**User Story**

As the system, I want to validate article content before sending it to the model.

**Priority:** Must Have

### Acceptance Criteria

- Empty article content is not sent to the translation model.
- Unsupported or invalid request data is rejected.
- The configured translation size/processing limits are enforced.
- Long but supported articles use the long-article translation workflow.

---

## SEC-05 — Error Handling

**User Story**

As a user, I want clear feedback if an operation fails.

**Priority:** Must Have

### Acceptance Criteria

The system handles at minimum:

- Login/registration errors
- Article-not-found errors
- Article loading errors
- Translation errors
- Translation model/service errors
- History errors
- Favorite errors
- PDF export errors

Sensitive internal stack traces or secrets must not be displayed to users.

---

# 6. Explicitly Out of Scope for End Users

The following functions are **not included** in the user-facing product:

- Upload PDF for translation
- Upload Word documents
- Upload TXT files
- Paste arbitrary uploaded article files
- Create personal source articles for translation
- Replace an existing website article with a user file

Translation only begins from an article available in the website's article database/content source.

---

# 7. Recommended MVP

## Academic / Model Requirements

- MODEL-01 — Select Transformer-Based Model
- MODEL-02 — Prepare Dataset
- MODEL-03 — Train/Fine-Tune Model
- MODEL-04 — Train/Validation/Test Split
- MODEL-05 — Evaluate Model
- MODEL-06 — Translation API
- MODEL-07 — Long Article Chunking

## Core Web MVP

- AUTH-01 — Register
- AUTH-02 — Login
- AUTH-03 — Logout
- HOME-01 — Display Medical/Health Articles
- ARTICLE-01 — Article List
- ARTICLE-02 — Article Detail
- ARTICLE-03 — Original Article Read-Only
- ARTICLE-04 — No User Upload
- SEARCH-01 — Search Articles
- TRANS-01 — Translate Selected Article
- TRANS-02 — Translate Long Articles
- TRANS-03 — View English + Vietnamese
- HIST-01 — Save Translation History
- HIST-02 — View Translation History
- HIST-03 — View Translation Detail
- FAV-01 — Add Favorite
- FAV-02 — Remove Favorite
- FAV-03 — View Favorites
- PDF-01 — Export Vietnamese Translation to PDF
- SEC-01 — Secure Password Storage
- SEC-02 — Protect History
- SEC-03 — Protect Favorites
- SEC-04 — Translation Validation
- SEC-05 — Error Handling

---

# 8. Recommended Navigation

```text
Home
│
├── Featured Articles
├── Latest Articles
├── Article Categories
└── Article Cards
       ↓
   Article Detail
       ├── Read English Article
       ├── Add to Favorites
       └── Translate
              ↓
        Translation Result
              ├── English
              ├── Vietnamese
              ├── Copy
              └── Export PDF

Articles
├── Search
├── Category Filter
├── Article List
└── Article Detail

My Library
├── Favorites
└── Translation History

Account
├── Profile
├── Change Password
└── Logout
```

Admin:

```text
Admin
├── Article Management
│   ├── Article List
│   ├── Add Article
│   ├── Edit Article
│   ├── Hide/Remove Article
│   └── Categories
└── User Management
```

---

# 9. Main Translation Flow

```text
User opens Home
      ↓
Website loads available health/medical articles
      ↓
User chooses one article
      ↓
Article Detail
      ↓
User reads English content
      ↓
User selects Translate
      ↓
Authentication check
      ↓
Get article content from database
      ↓
Validate content
      ↓
Is article longer than model limit?
      │
      ├── No ────────────────┐
      │                      ↓
      └── Yes → Split into chunks
                             ↓
                   Transformer Model
                             ↓
                    English → Vietnamese
                             ↓
                   Merge translated chunks
                             ↓
                   Display translation result
                             ↓
                     Save history record
                             ↓
               ┌─────────────┴────────────┐
               ↓                          ↓
         Add Favorite                Export PDF
```

---

# 10. Suggested Database Entities

## User

```text
User
- id
- name
- email
- password_hash
- role
- status
- created_at
- updated_at
```

## Category

```text
Category
- id
- name
- slug
- created_at
- updated_at
```

## Article

```text
Article
- id
- category_id
- title
- authors
- abstract
- content_en
- thumbnail_url
- source_name
- source_url
- publication_date
- status
- is_featured
- created_at
- updated_at
```

## Translation

```text
Translation
- id
- user_id
- article_id
- translated_text_vi
- model_version
- created_at
- updated_at
```

## Favorite

```text
Favorite
- id
- user_id
- article_id
- created_at
```

---

# 11. Main Entity Relationships

```text
Category
   1
   │
   └────────< Article
                 │
                 │ 1
                 ├────────< Translation >──────── User
                 │
                 └────────< Favorite >─────────── User
```

Explanation:

- One Category can contain many Articles.
- One Article can have many user translation records.
- One User can have many Translation History records.
- Users and Articles have a many-to-many relationship through Favorite.

---

# 12. Main Pages

## Public Pages

1. Home
2. Article List
3. Article Detail
4. Search Results
5. Login
6. Register
7. Forgot Password

## Logged-in User Pages

1. Translation Result
2. Translation History
3. Translation History Detail
4. Favorites
5. Profile
6. Change Password

## Admin Pages

1. Admin Dashboard
2. Article Management
3. Add/Edit Article
4. Category Management
5. User Management

---

# 13. Priority Summary

| ID | Feature | Priority |
|---|---|---|
| AUTH-01 | Register | Must |
| AUTH-02 | Login | Must |
| AUTH-03 | Logout | Must |
| AUTH-04 | Forgot Password | Should |
| HOME-01 | Homepage Article Feed | Must |
| HOME-02 | Featured Articles | Should |
| HOME-03 | Latest Articles | Should |
| HOME-04 | Categories | Should |
| ARTICLE-01 | Article List | Must |
| ARTICLE-02 | Article Detail | Must |
| ARTICLE-03 | Read-Only Source Article | Must |
| ARTICLE-04 | No User Upload | Must |
| ARTICLE-05 | Pagination | Should |
| SEARCH-01 | Search Articles | Must |
| SEARCH-02 | Filter by Category | Should |
| SEARCH-03 | Sort Articles | Could |
| TRANS-01 | Translate Selected Article | Must |
| TRANS-02 | Long Article Translation | Must |
| TRANS-03 | English/Vietnamese View | Must |
| TRANS-04 | Copy Translation | Should |
| TRANS-05 | Reuse Existing Translation | Could |
| HIST-01 | Save Translation History | Must |
| HIST-02 | View History | Must |
| HIST-03 | View History Detail | Must |
| HIST-04 | Delete History | Should |
| HIST-05 | Search History | Should |
| FAV-01 | Add Favorite | Must |
| FAV-02 | Remove Favorite | Must |
| FAV-03 | View Favorites | Must |
| FAV-04 | Favorite from Browsing UI | Should |
| PDF-01 | Export Translation PDF | Must |
| PDF-02 | Article Metadata in PDF | Should |
| PDF-03 | Bilingual PDF | Could |
| USER-01 | View Profile | Should |
| USER-02 | Update Profile | Should |
| USER-03 | Change Password | Should |
| MODEL-01 | Transformer Model | Must |
| MODEL-02 | English–Vietnamese Dataset | Must |
| MODEL-03 | Train/Fine-Tune | Must |
| MODEL-04 | Train/Val/Test Split | Must |
| MODEL-05 | Evaluation | Must |
| MODEL-06 | Translation API | Must |
| MODEL-07 | Long Article Chunking | Must |
| MODEL-08 | Model Version Tracking | Could |
| ADMIN-01 | Admin Authorization | Must |
| ADMIN-02 | Article Management List | Must |
| ADMIN-03 | Add Article | Should |
| ADMIN-04 | Edit Article | Should |
| ADMIN-05 | Hide/Remove Article | Should |
| ADMIN-06 | Categories | Could |
| ADMIN-07 | View Users | Could |
| SEC-01 | Password Security | Must |
| SEC-02 | Protect History | Must |
| SEC-03 | Protect Favorites | Must |
| SEC-04 | Translation Validation | Must |
| SEC-05 | Error Handling | Must |

---

# 14. Recommended Sprint Breakdown

## Sprint 1 — Authentication + Article Browsing

- Register
- Login
- Logout
- Home page
- Article list
- Article detail
- Search article
- Basic database

## Sprint 2 — Translation Model Integration

- Translation API
- Translate article
- Long-text chunking
- Translation result page
- English/Vietnamese comparison
- Model error handling

## Sprint 3 — Personal Library

- Translation history
- Translation detail
- Favorites
- Search history
- Authorization

## Sprint 4 — Export + Content Improvements

- PDF export
- Featured articles
- Latest articles
- Category filtering
- Profile

## Sprint 5 — Admin + Finalization

- Article management
- Category management
- User management
- Security review
- Testing
- Final report/demo preparation

---

# 15. Definition of Done

A backlog item is considered **Done** when:

- All Acceptance Criteria are satisfied.
- Required frontend UI is implemented.
- Required backend logic is implemented.
- Frontend and backend are connected.
- Authorization rules are enforced.
- Error cases are handled.
- The feature has been tested.
- No critical defect prevents normal use.
- Code is committed to the team repository.
- Relevant API behavior is documented.

---

# 16. Suggested Final Demo Scenario

```text
1. Open the website.
2. Homepage displays available health and medical articles.
3. Browse/search for an article.
4. Select an article.
5. Read the original English article.
6. Register or log in.
7. Add the article to Favorites.
8. Select Translate.
9. The system sends article content to the Transformer model.
10. The model translates English → Vietnamese.
11. The website displays English and Vietnamese content.
12. The translation is automatically saved to Translation History.
13. Open Translation History and reopen the translated article.
14. Open Favorites and verify the saved article.
15. Export the Vietnamese translation to PDF.
```

This demo covers the core NLP model requirement and the main product functions without requiring any user document upload.
