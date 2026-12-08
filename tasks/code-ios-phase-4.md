# CODE TASK: iOS Phase 4 — Support, Disputes, KYC Uploads

**Branch**: `ios/phase-4-support` (off `ios/phase-2-auth`)
**Priority**: P1 — unblocks Phase 5
**Status**: 📋 Ready to start
**Scope**: 3 views + 1 test file

---

## Deliverables

### Views (3 files)

#### 1. `ios/Vrenum/Vrenum/Views/Support/TicketsView.swift`
- List support tickets with status badges
- Create new ticket button → modal with subject + message
- Tap ticket → detail view with reply thread
- POST `/api/support/tickets` to create
- GET `/api/support/tickets` to list
- GET `/api/support/tickets/{id}` to detail
- POST `/api/support/tickets/{id}/reply` to add reply

#### 2. `ios/Vrenum/Vrenum/Views/Disputes/DisputesView.swift`
- List disputes with status (open, resolved, rejected)
- Create dispute button → modal with service + reason
- Tap dispute → detail with evidence upload
- Evidence upload uses `BackgroundUpload.upload()` (survives kill)
- POST `/api/disputes` to create
- GET `/api/disputes` to list
- POST `/api/disputes/{id}/evidence` to upload file

#### 3. `ios/Vrenum/Vrenum/Views/KYC/KYCUploadView.swift`
- Document type picker (passport, ID, license)
- Photo picker → capture or library
- Upload via `BackgroundUpload.upload()` to `/api/kyc/upload`
- Show upload progress
- List previously uploaded documents
- GET `/api/kyc/documents` to list
- POST `/api/kyc/upload` to submit

### Test File (1 file)

#### `ios/Vrenum/VrenumTests/SupportDisputesTests.swift`
- 8 XCTest cases:
  - `testTicketsListLoads` — GET `/api/support/tickets` returns list
  - `testCreateTicketSucceeds` — POST `/api/support/tickets` creates ticket
  - `testTicketDetailLoads` — GET `/api/support/tickets/{id}` returns detail
  - `testReplyToTicketSucceeds` — POST `/api/support/tickets/{id}/reply` adds reply
  - `testDisputesListLoads` — GET `/api/disputes` returns list
  - `testCreateDisputeSucceeds` — POST `/api/disputes` creates dispute
  - `testEvidenceUploadSurvivesKill` — BackgroundUpload persists across app kill
  - `testKYCDocumentUploadSucceeds` — POST `/api/kyc/upload` uploads document

---

## Backend Endpoints (Already Exist)

All endpoints already exist in backend. No backend changes needed.

- `GET /api/support/tickets` — list user's tickets
- `POST /api/support/tickets` — create ticket
- `GET /api/support/tickets/{id}` — get ticket detail
- `POST /api/support/tickets/{id}/reply` — add reply
- `GET /api/disputes` — list user's disputes
- `POST /api/disputes` — create dispute
- `POST /api/disputes/{id}/evidence` — upload evidence file
- `GET /api/kyc/documents` — list uploaded documents
- `POST /api/kyc/upload` — upload KYC document

---

## Implementation Notes

1. **BackgroundUpload Integration**
   - Evidence and KYC uploads must use `BackgroundUpload.upload(data:to:token:)`
   - Survives app kill/background
   - On app launch, `AppDelegate` calls `BackgroundUpload.shared.recoverPending(token:)`

2. **File Handling**
   - Use `UIImagePickerController` for photo selection
   - Convert image to JPEG data before upload
   - Show upload progress via `URLSessionDelegate`

3. **Error Handling**
   - Network errors → show retry button
   - Upload failures → persist in BackgroundUpload journal
   - 401 → auto-refresh via `SessionStore.perform()`

4. **UI Patterns**
   - Match existing tab views (DashboardView, VerifyView, etc.)
   - Use `.quaternary` background for input fields
   - Show loading spinner during network calls
   - Disable buttons while loading

---

## Done When

- [ ] All 3 views created and wired to MainTabView
- [ ] All 8 XCTest cases passing
- [ ] No flake8/bandit errors on Python side
- [ ] All 5 CI jobs still passing (57/57 ads, 105/105 jest, 0 vulns)
- [ ] Commit pushed to `ios/phase-4-support`
