# Scheduling Instructions and Templates

This document explains the new scheduling instructions and templates functionality that allows users to provide custom scheduling logic.

## Overview

The roster system now supports:
- **Scheduling Instructions**: User-defined rules for how to create schedules
- **Scheduling Templates**: Pre-defined patterns that can be applied to rosters
- **Automatic Scheduling**: Algorithm that applies user preferences to generate rosters

## Features

### 1. Scheduling Instructions

Four types of instructions are supported:

#### Availability Instructions
Define staff availability and preferences:
- Available days of the week
- Preferred shift types
- Specific unavailable dates
- Priority level

#### Pattern Instructions
Create repeating work patterns:
- Pattern definition (e.g., "M M M O O")
- Repeat option
- Date range for application
- Staff assignment

#### Balance Instructions
Ensure fair workload distribution:
- Equal hours distribution
- Weekend work balance
- Shift type balance
- Target values per staff member

#### Constraint Instructions
Set scheduling constraints:
- Maximum consecutive working days
- Minimum rest between shifts
- Maximum hours per week
- No night-to-morning shift transitions

### 2. Scheduling Templates

Pre-defined patterns that can be quickly applied:

#### Included Templates
- **Classic 3-2 Pattern**: 3 working days, 2 days off
- **4-1 Work Week**: 4 working days, 1 day off
- **Weekend Balanced**: Saturday-Sunday off pattern
- **8-Hour Rotation**: Full shift rotation with rest
- **12-Hour Pattern**: Alternating 12-hour shifts
- **Mixed Shift Flex**: Varied shift pattern
- **Pharmacy Standard**: Morning/afternoon focused
- **Hospital Coverage**: 24/7 coverage pattern

#### Creating Custom Templates
Templates use JSON pattern definition:
```json
{
  "pattern": ["M", "M", "M", "O", "O"],
  "repeat": true
}
```

Pattern codes:
- M = Morning shift
- A = Afternoon shift
- E = Evening shift
- N = Night shift
- O = Off day

### 3. Scheduling Algorithm

The system processes instructions by priority:
1. **Critical** instructions first
2. **High** priority
3. **Medium** priority
4. **Low** priority

Within each priority level:
1. Availability rules are applied
2. Pattern instructions are processed
3. Balance instructions ensure fairness
4. Constraint rules are enforced

## Usage

### Adding Scheduling Instructions

1. Navigate to a roster detail page
2. Click "Scheduling Instructions"
3. Click "Add Instruction"
4. Choose instruction type and fill the form
5. Set priority level
6. Select affected staff members

### Applying Templates

1. Go to Templates from the navigation menu
2. Choose a template and click "Apply"
3. Select the target roster
4. Confirm application (replaces existing schedules)

### Processing Instructions

1. After adding instructions, click "Apply Instructions"
2. The system generates a new schedule based on all rules
3. Conflicts are resolved by priority
4. Results can be viewed in the roster detail

## Database Models

### SchedulingTemplate
- `name`: Template name
- `description`: Template description
- `department`: Associated department
- `pattern`: JSON pattern definition
- `is_active`: Template status

### SchedulingInstruction
- `roster`: Target roster
- `instruction_type`: Type of instruction
- `title`: Instruction title
- `description`: Detailed description
- `staff`: Affected staff members
- `priority`: Priority level
- `instruction_data`: JSON data with instruction details
- `created_by`: User who created it

### SchedulingRule
- `instruction`: Parent instruction
- `rule_type`: Type of automated rule
- `parameters`: Rule parameters
- `weight`: Importance weight for optimization

## Examples

### Example 1: Weekend Preference
```
Type: Availability
Title: Weekend Workers Only
Staff: [John, Mary]
Availability: Saturday, Sunday
Preferred: Morning shift
Priority: High
```

### Example 2: Work-Life Balance
```
Type: Constraint
Title: Maximum 5 Consecutive Days
Staff: All Staff
Constraint: Maximum consecutive working days
Value: 5
Priority: Critical
```

### Example 3: Fair Distribution
```
Type: Balance
Title: Equal Weekend Work
Staff: All Staff
Balance Type: Weekend Work Balance
Target: 2 weekend days per month
Priority: Medium
```

## API Integration

The instruction processing can be triggered:
- Manually via the web interface
- Programmatically via Django management commands
- Through scheduled tasks for automatic roster generation

## Future Enhancements

Potential improvements:
- Machine learning optimization
- Real-time conflict detection
- Staff satisfaction feedback
- Historical pattern analysis
- Integration with HR systems

## Troubleshooting

### Common Issues

1. **Instructions not applying**: Check priority order and conflicts
2. **Patterns not working**: Verify JSON syntax and pattern codes
3. **Balance issues**: Review target values and staff assignments
4. **Constraint violations**: Check for conflicting rules

### Debug Tips

- Use the instruction priority system to resolve conflicts
- Test patterns with small date ranges first
- Review generated schedules after applying instructions
- Check staff availability templates for overlapping rules

## Security Considerations

- All instructions require authentication
- Template creation restricted to authorized users
- Instruction history is logged for audit purposes
- JSON data is validated for security

This scheduling system provides powerful, flexible automation while maintaining transparency and control over roster creation processes.
