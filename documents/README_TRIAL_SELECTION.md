# Trial Selection Management Feature Documentation

## Overview

The Trial Selection Management feature allows users to save and restore named trial selections in the "Search References" section. This helps avoid having to reselect trials when the application is closed and reopened, and enables sharing of trial selections or returning to specific research configurations.

## How to Use

### 1. Access Trial Selection Management
1. Navigate to the "Search References" section
2. Apply your desired filters (sponsors, phases, therapeutic areas, etc.)
3. Click "Search References" to display trials
4. The "Trial Selection Management" interface will appear below the selection controls

### 2. Saving a Trial Selection

#### Step 1: Select Trials
- Use the checkboxes next to trials to select the ones you want to save
- You can use "Select All" or "Select None" buttons for quick selection
- Use "Hide Non-Selected" to focus on your selected trials

#### Step 2: Save the Selection
1. In the "💾 Save Current Selection" section, enter a descriptive name for your selection
   - Example names: "Phase 2 Cardiac Studies", "Orthocell Trials", "High Enrollment BM-MSC"
2. Click the "💾 Save Selection" button
3. You'll see a confirmation message showing how many trials were saved
4. The selection name field will be cleared automatically on successful save

#### Important Notes:
- Selection names must be unique (the system will suggest alternatives if needed)
- The current filter context is saved with your selection for reference
- You can save as many different selections as needed

### 3. Loading a Saved Selection

#### Step 1: Choose a Selection
1. In the "📁 Load Saved Selection" section, click the dropdown
2. Browse available saved selections, which show:
   - Selection name and trial count
   - Filter context summary (cell source, sponsors, etc.)
   - Date and time when saved

#### Step 2: Load the Selection
1. Choose a selection from the dropdown
2. Click "📂 Load Selection"
3. The trial checkboxes will automatically update to match the saved selection
4. You'll see a confirmation message showing how many trials were loaded

#### Important Notes:
- Only trials that match your current search results will be selected
- If some trials from the saved selection aren't in your current results, you'll be notified
- The selection will work with any filter combination, but works best with similar filters

### 4. Managing Saved Selections

#### Deleting Selections
1. Select a saved selection from the dropdown
2. Click "🗑️ Delete Selection"
3. Confirm the deletion
4. The selection will be permanently removed

#### Organizing Selections
- Use descriptive names to make selections easy to find
- Consider including context in names (e.g., "Cardiovascular_Phase2_2024")
- The interface shows the most recently saved selections first

## Features

### Automatic Context Saving
When you save a selection, the system automatically captures:
- **Selected trial NCT IDs**: The core of your selection
- **Filter context**: Cell sources, therapeutic areas, regions, phases, status, sponsors, minimum enrollment
- **Timestamp**: When the selection was created and last modified
- **Metadata**: Selection name, trial count, version info

### Smart Loading
- **Flexible matching**: Works with different filter combinations
- **Partial matching**: Handles cases where some trials aren't in current results
- **Clear feedback**: Shows exactly how many trials were loaded vs. saved

### Persistent Storage
- **JSON format**: Selections stored in human-readable JSON files
- **File location**: `trial_selections/` directory in your project folder
- **Backup friendly**: Easy to backup, transfer, or version control
- **Cross-platform**: Works on macOS, Windows, and Linux

### User-Friendly Interface
- **Visual feedback**: Clear success/error messages for all operations
- **Smart naming**: Prevents duplicate names and suggests alternatives
- **Rich previews**: See trial counts, filters, and timestamps before loading
- **Seamless integration**: Works alongside existing trial selection controls

## Use Cases

### Research Workflows
- **Comparative studies**: Save different trial cohorts for comparison
- **Follow-up research**: Return to specific trial groups across sessions
- **Collaboration**: Share selections with team members
- **Documentation**: Track which trials were analyzed for specific research questions

### Data Analysis
- **Subset analysis**: Focus on specific trial types or sponsors
- **Temporal analysis**: Save selections for different time periods
- **Quality control**: Maintain consistent trial groups across analysis sessions
- **Reproducibility**: Ensure exact trial selections can be recreated

### Practical Examples
- **"FDA_Approved_Products"**: Trials with known commercial products
- **"Large_Enrollment"**: Trials with >100 participants
- **"Cardiac_BM_MSC"**: Bone marrow MSC trials for cardiovascular conditions
- **"Phase2_Complete"**: Completed Phase 2 trials for efficacy analysis

## File Structure

### Storage Location
```
MSC_data/
├── trial_selections/
│   ├── Phase2_Cardiac_Studies_selection.json
│   ├── Orthocell_Trials_selection.json
│   └── High_Enrollment_BM_MSC_selection.json
```

### File Format
Each selection file contains:
```json
{
  "selection_name": "Phase2_Cardiac_Studies",
  "selected_trial_ids": ["NCT00136903", "NCT00284986", ...],
  "selection_count": 15,
  "filter_context": {
    "cell_source": ["bone-marrow-derived"],
    "therapeutic_area": ["Cardiovascular"],
    "phase": ["Phase 2"],
    "sponsors": ["Orthocell"],
    "min_enrollment": 50
  },
  "created_timestamp": "2024-08-11T15:30:45",
  "last_modified": "2024-08-11T15:30:45",
  "version": "1.0"
}
```

## Integration

### Seamless Workflow
The trial selection management integrates perfectly with existing features:

1. **Filter → Search → Select → Save**
2. **Load → Analyze → Modify → Save as New**
3. **Compare → Document → Share**

### Compatible Features
- ✅ **Hide Non-Selected**: Works with saved selections
- ✅ **Trial Analysis Tools**: All analysis features work with loaded selections
- ✅ **PDF Viewer**: Reference viewing works normally
- ✅ **Notes System**: Trial notes persist regardless of selection changes
- ✅ **Discovery Tools**: Can save selections including discovered trials

## Technical Details

### Performance
- **Fast loading**: Selections load instantly regardless of size
- **Memory efficient**: Only stores NCT IDs, not full trial data
- **Scalable**: No practical limit on number of saved selections

### Error Handling
- **Validation**: Prevents invalid names and empty selections
- **Graceful degradation**: Handles missing trials or corrupted files
- **Clear feedback**: Detailed error messages for troubleshooting

### Data Integrity
- **Atomic operations**: Save/load operations are atomic
- **Backup friendly**: JSON format is version-control friendly
- **Cross-session persistence**: Selections survive app restarts

## Troubleshooting

### Common Issues

**"No trials selected to save"**
- Make sure you've checked at least one trial checkbox before saving

**"Name already exists"**
- Choose a different name or add a number/date suffix
- The system will suggest alternatives

**"Failed to load selection"**
- Check that the selection file still exists
- Verify the file isn't corrupted (should be valid JSON)

**"Loaded X of Y trials"**
- Some trials from your saved selection aren't in the current search results
- Try adjusting your filters to include more trials
- This is normal when using different filter combinations

### Best Practices

1. **Use descriptive names**: Make selections easy to identify later
2. **Include context**: Add filter info to selection names when helpful
3. **Regular cleanup**: Delete selections you no longer need
4. **Backup important selections**: Copy JSON files for important research
5. **Document your workflow**: Keep notes about what each selection represents

## Future Enhancements

Potential future improvements:
- **Export/Import**: Share selections between different installations
- **Tagging system**: Organize selections with tags or categories
- **Bulk operations**: Select/deselect multiple saved selections
- **Smart suggestions**: AI-powered suggestions for related trials
- **Integration with analysis pipelines**: Automatically apply selections to analysis workflows
