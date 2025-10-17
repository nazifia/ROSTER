# Step-by-Step Guide to Creating a Roster

## Overview
This pharmacy scheduling application allows you to create comprehensive staff rosters with automated scheduling, leave management, and Excel export capabilities. Here's how to create a roster from start to finish:

---

## Step 1: Set Up Your Foundation

### 1.1 Create Departments
- Navigate to **Admin** or use the built-in department management
- Create departments (e.g., "Pharmacy", "Clinical", "Administrative")
- Each staff member must belong to a department

### 1.2 Add Staff Members
- Go to **Staff → Create Staff** 
- Required information:
  - First Name, Last Name
  - Role (Pharmacist, Technician, Assistant, Intern)
  - Department
  - Maximum hours per week (default: 40)
  - Email and Phone (optional)

### 1.3 Define Shift Types
- Create shift templates with:
  - **Shift Name**: e.g., "Morning Shift"
  - **Shift Type**: Morning, Afternoon, Evening, Night, or Off
  - **Start Time**: e.g., 08:00
  - **End Time**: e.g., 16:00  
  - **Duration**: e.g., 8 hours

---

## Step 2: Create the Master Roster

### 2.1 Navigate to Roster Creation
- Go to **Rosters → Create Roster** or visit `/rosters/create/`
- Fill in the basic roster information:
  - **Roster Name**: e.g., "October 2024 Pharmacy"
  - **Department**: Select the department for this roster
  - **Start Date**: First day of the roster period
  - **End Date**: Last day of the roster period
  - **Active Status**: Keep checked for active rosters

### 2.2 Review and Save
- Review the roster details
- Click **"Create Roster"** to establish the master record
- The system will create an empty roster template with the specified date range

---

## Step 3: Populate the Schedule

### 3.1 Manual Scheduling (Recommended for Control)
- Navigate to **Roster Detail** page (`/rosters/[id]/`)
- Click **"Add Schedule"** for each day or use bulk scheduling
- For each schedule entry:
  - **Staff Member**: Select from dropdown
  - **Date**: Select the specific day
  - **Shift**: Choose appropriate shift type
  - **Status**: Scheduled, Working, or Off
  - **Notes**: Optional (e.g., "Training day")

### 3.2 Bulk Scheduling (Faster for Patterns)
- Click **"Bulk Schedule"** on roster detail page
- Select multiple staff members
- Choose date range
- Select shift type
- Set status for all selected entries
- Click **"Create Bulk Schedules"**

### 3.3 Advanced Scheduling with Templates
- Go to **Templates → Create Scheduling Template**
- Create reusable patterns like "2 weeks morning, 1 week off"
- Apply templates to rosters for automated scheduling

---

## Step 4: Add Scheduling Rules & Instructions

### 4.1 Create Scheduling Instructions
- On roster detail page, click **"Scheduling Instructions"**
- Choose instruction types:

**Availability Instructions:**
- Mark staff unavailable on specific dates
- Set preferred shift types
- Manage weekend availability

**Pattern Instructions:**
- Create repeating patterns (e.g., "M M M O O")
- Set start/end dates for the pattern
- Apply to specific staff members

**Balance Instructions:**
- Ensure equal workload distribution
- Balance weekend assignments
- Manage shift type distribution

**Constraint Instructions:**
- Set maximum consecutive working days
- Minimum rest hours between shifts
- Maximum weekly hours per staff member

### 4.2 Apply Instructions
- After creating instructions, click **"Apply Scheduling Instructions"**
- The system will automatically adjust the schedule based on your rules

---

## Step 5: Manage Leave Requests

### 5.1 Submit Leave Requests
- Go to **Leave Requests → New Leave Request**
- Select staff member and leave dates
- Provide reason for leave
- System checks for overlapping requests and conflicts

### 5.2 Approve/Reject Requests
- Review pending leave requests
- Click **Approve** (green checkmark) or **Reject** (red X)
- Approved leave automatically updates the roster with "Leave" status
- Rejected requests are marked but don't affect scheduling

---

## Step 6: Review and Finalize

### 6.1 View Roster Details
- Check the **Roster Detail** page for a calendar view
- Verify all days are covered
- Check staff work hour compliance
- Review call duty assignments

### 6.2 Handle Schedule Conflicts
- Look for warnings about:
  - Overlapping assignments
  - Exceeded weekly hours
  - Inadequate staff coverage
  - Double bookings

### 6.3 Make Adjustments
- Click **"Edit"** on individual schedule entries
- Reassign staff as needed
- Add notes for special circumstances

---

## Step 7: Export and Distribute

### 7.1 Excel Export
- Click **"Export Roster"** on roster detail page
- Choose export format:
  - **Standard Excel**: All schedule data in tabular format
  - **Excel Format**: Specialized NHIA pharmacy format
- Download the .xlsx file

### 7.2 Print Format
- Click **"Excel Format Detail"** for pharmacy-specific layout
- This matches the CALLS sheet format with:
  - Staff names in PHARM [LAST] [FIRST] format
  - Daily shift assignments
  - Call duty schedules

### 7.3 Distribution
- Share Excel file with pharmacy management
- Post printable versions for staff visibility
- Keep for record-keeping and compliance

---

## Step 8: Ongoing Management

### 8.1 Daily Updates
- Make real-time changes to schedule
- Handle unexpected absences
- Update call duty assignments

### 8.2 Monthly Maintenance
- Create new roster for the next period
- Archive completed rosters
- Update staff availability and constraints

### 8.3 Reporting
- Generate roster analytics
- Track staff utilization
- Monitor leave patterns

---

## Pro Tips & Best Practices

### 📋 Planning Phase
- Create rosters 2-4 weeks in advance
- Consider public holidays and peak periods
- Account for staff training days

### ⚖️ Workload Balance
- Use balance instructions to ensure fair distribution
- Monitor weekly hours automatically
- Rotate undesirable shifts

### 🔄 Template Usage
- Save common scheduling patterns as templates
- Apply templates consistently across months
- Modify templates for seasonal variations

### ✅ Quality Assurance
- Double-check staff availability before finalizing
- Verify call duty coverage for all days
- Test Excel export format compatibility

### 📱 Communication
- Share finalized rosters with staff promptly
- Provide advance notice of schedule changes
- Maintain an updated digital version accessible to all

---

## Keyboard Shortcuts & Navigation
- **Dashboard**: Home page shows overview statistics
- **Quick Access**: Use sidebar navigation for specific functions
- **Bulk Actions**: Shift+click for multi-select in lists
- **Calendar View**: Click any date to see detailed assignments

---

## URL Navigation Reference
| Feature | URL Path | Description |
|---------|----------|-------------|
| Dashboard | `/` | Overview and statistics |
| Rosters List | `/rosters/` | View all rosters |
| Create Roster | `/rosters/create/` | New roster creation |
| Roster Detail | `/rosters/[id]/` | View/edit specific roster |
| Staff List | `/staff/` | Manage staff members |
| Leave Requests | `/leave-requests/` | Manage leave requests |
| Templates | `/templates/` | Manage scheduling templates |
| Export Excel | `/rosters/[id]/export/` | Download roster as Excel |

---

## Troubleshooting Common Issues

### ❌ Common Problems & Solutions

**Issue: Staff not appearing in dropdown**
- Solution: Ensure staff member is marked as "Active" and assigned to the correct department

**Issue: Overlapping schedule assignments**
- Solution: Use scheduling instructions to detect and prevent conflicts automatically

**Issue: Excel export not working**
- Solution: Check that you have sufficient permissions and the roster has at least one schedule entry

**Issue: Leave requests conflicting with existing schedules**
- Solution: The system automatically prevents overlapping leave. Check existing schedules before approving

**Issue: Templates not applying correctly**
- Solution: Ensure template pattern is valid JSON syntax and matches the roster date range

---

## Security & Data Management

### 🔒 Data Protection
- Regular backups of roster data
- Limited access for schedule modifications
- Audit trail for changes

### 📊 Data Integrity
- Automatic validation of schedule overlaps
- Staff working hour compliance checking
- Leave request conflict detection

---

This step-by-step process ensures you create comprehensive, compliant, and well-organized pharmacy rosters that match NHIA standards and provide optimal staff management.
