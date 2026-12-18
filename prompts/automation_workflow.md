# Automation Workflow
1. Brief (Bangla/English) -> parse_command spec.
2. Plot: plot_layout + rajuk_check (general guidance, verify officially).
3. Rooms: check_constraints + layout_score + orientation/window hints.
4. Draw: floor_plan, parametric_room, structural_grid (concept only).
5. Check: validate_drawing + audit_repair; snapshot_history before edits.
6. Deliver: export_dxf (R12), drawing_to_svg, isometric_preview,
   quantity_takeoff + boq_export, autolisp_script for AutoCAD.
