# Trial Notes Feature Documentation

## Overview

The Trial Notes feature allows users to take and save notes for each clinical trial in the "Search References" section. Notes are automatically saved and support simple formatting options.

## How to Use

### 1. Access Trial Notes
1. Navigate to the "Search References" section
2. Click on any trial to view its details
3. Click the **📝 Show Notes** button next to the PDF viewer button
4. The notes section will appear below the trial details

### 2. Taking Notes
- **Manual save**: Click the 💾 "Save Notes" button to save your notes
- **Clear notes**: Click the 🗑️ "Clear Notes" button to remove all content
- **Real-time preview**: See formatted preview as you type

### 3. Formatting Options

#### Formatting Toolbar
- **𝐁 Bold**: Add bold text formatting
- **𝐼 Italic**: Add italic text formatting  
- **U Underline**: Add underlined text formatting
- **• Bullet**: Start a bullet point
- **→ Indent**: Add indentation

#### Manual Formatting
You can also type formatting directly in the textarea:
- `**bold text**` for **bold text**
- `*italic text*` for *italic text*
- `__underlined text__` for __underlined text__
- `- ` or `• ` at the start of a line for bullet points
- Use spaces or tabs at the beginning of lines for indentation

### 4. Formatted Preview
- The "📖 Formatted Preview" section shows how your notes will look with formatting applied
- This updates in real-time as you type

### 5. Save Status
- Green ✅ "Notes saved successfully" indicates successful saving
- Red ❌ "Failed to save notes" indicates an error occurred
- The status appears in the bottom-right of the notes section after clicking Save

## File Storage

### Location
Notes are stored in the `trial_notes/` directory within your project folder.

### File Structure
```
trial_notes/
├── {NCT_ID}_notes.json
├── {NCT_ID}_notes.json
└── ...
```

### File Format
Each notes file contains:
```json
{
  "nct_id": "NCT00136903",
  "notes_content": "Your notes content with formatting...",
  "created_timestamp": "2025-08-07T10:30:00.000Z",
  "last_modified": "2025-08-07T10:35:00.000Z",
  "version": "1.0"
}
```

## Features

### Manual Saving
- Click the 💾 "Save Notes" button to save your notes
- Clear feedback on save success or failure
- Notes only saved when you explicitly choose to save

### Simple Formatting
- **Bold**: `**text**` → **text**
- **Italic**: `*text*` → *text*  
- **Underline**: `__text__` → __text__
- **Bullets**: `- text` or `• text` → • text
- **Indentation**: Leading spaces or tabs for hierarchical organization

### Real-time Preview
- See formatted output as you type
- Helps ensure formatting is applied correctly
- Updates instantly with textarea changes

### Persistent Storage
- Notes are linked to specific NCT IDs
- Survive application restarts
- JSON format for easy backup and portability

## Integration

### Seamless UI Integration
- Toggleable interface that doesn't interfere with existing functionality
- Positioned alongside PDF viewer for easy reference
- Consistent styling with the rest of the dashboard

### Trial-Specific Organization
- Each trial has its own dedicated notes file
- Easy to find and manage notes for specific studies
- NCT ID-based organization prevents conflicts

## Technical Details

### Components
- **notes_manager.py**: Handles file operations and data management
- **notes_ui.py**: Creates the user interface components
- **notes_callbacks.py**: Manages interactive functionality
- **trial_notes/**: Directory for storing all notes files

### Callbacks
- Auto-save on textarea change (debounced)
- Manual save button
- Clear notes functionality
- Formatting button helpers
- Real-time preview updates

### Error Handling
- Graceful handling of file system errors
- User feedback for save operations
- Fallback behavior for missing or corrupted files

## Tips for Best Results

1. **Use formatting consistently** for better organization
2. **Save important notes manually** for immediate confirmation
3. **Use bullet points and indentation** for structured notes
4. **Check the preview** to ensure formatting appears as expected
5. **Keep notes concise** but comprehensive for better readability

## Future Enhancements

Potential improvements could include:
- Rich text editor with WYSIWYG interface
- Note searching and filtering capabilities
- Export options (PDF, Word, etc.)
- Note sharing and collaboration features
- Integration with external note-taking systems
