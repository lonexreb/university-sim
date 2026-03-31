// Campus layout and configuration constants

export interface BuildingDef {
  id: string;
  label: string;
  pos: [number, number, number];
  size: [number, number, number];
  color: string;
}

export const CAMPUS_BUILDINGS: BuildingDef[] = [
  // Core
  { id: 'classroom1', label: 'Classroom A', pos: [-15, 0, -5], size: [8, 4, 6], color: '#4a90d9' },
  { id: 'classroom2', label: 'Classroom B', pos: [5, 0, -5], size: [8, 4, 6], color: '#4a90d9' },
  { id: 'library', label: 'Library', pos: [15, 0, -20], size: [10, 5, 8], color: '#8b7355' },
  { id: 'admin', label: 'Admin', pos: [-15, 0, -20], size: [8, 5, 6], color: '#cd853f' },
  { id: 'lab', label: 'Research Lab', pos: [-15, 0, 10], size: [8, 4, 6], color: '#5f9ea0' },
  // Social
  { id: 'cafeteria', label: 'Cafeteria', pos: [-5, 0, 0], size: [10, 3, 8], color: '#daa520' },
  { id: 'lounge', label: 'Student Lounge', pos: [10, 0, 0], size: [6, 3, 6], color: '#9370db' },
  // Specialized
  { id: 'hpc', label: 'HPC Center', pos: [5, 0, 10], size: [6, 4, 6], color: '#2f4f4f' },
  { id: 'conference', label: 'Conference Hall', pos: [-2, 0, 15], size: [10, 4, 8], color: '#708090' },
  { id: 'incubator', label: 'Incubator', pos: [-15, 0, 20], size: [8, 3, 6], color: '#ff6347' },
  { id: 'grant_office', label: 'Grant Office', pos: [10, 0, 20], size: [6, 4, 5], color: '#228b22' },
  // Gate
  { id: 'gate', label: 'Campus Gate', pos: [0, 0, -30], size: [4, 6, 2], color: '#b8860b' },
];

export const ROLE_COLORS: Record<string, string> = {
  professor: '#1e90ff',
  student: '#32cd32',
  staff: '#ffa500',
  it_staff: '#00ced1',
  management: '#ff4500',
  applicant: '#dda0dd',
};

export const ACTION_LOCATIONS: Record<string, string> = {
  // Professor
  write_paper: 'lab',
  submit_grant: 'grant_office',
  teach_class: 'classroom1',
  advise_student: 'library',
  review_paper: 'library',
  attend_conference: 'conference',
  collaborate: 'lab',
  serve_on_committee: 'admin',
  recruit_student: 'conference',
  file_patent: 'incubator',
  // Student
  attend_class: 'classroom2',
  study: 'library',
  do_research: 'lab',
  meet_advisor: 'admin',
  network: 'lounge',
  apply_for_internship: 'admin',
  join_club: 'lounge',
  collaborate_on_project: 'lab',
  submit_assignment: 'classroom2',
  attend_seminar: 'conference',
  apply_for_grant: 'grant_office',
  write_thesis: 'library',
  socialize: 'cafeteria',
  // Staff
  process_paperwork: 'admin',
  coordinate_event: 'conference',
  manage_lab: 'lab',
  assist_faculty: 'classroom1',
  manage_grants: 'grant_office',
  schedule_meeting: 'admin',
  order_supplies: 'admin',
  handle_student_inquiry: 'admin',
  file_report: 'admin',
  update_records: 'admin',
  // IT
  resolve_ticket: 'hpc',
  maintain_systems: 'hpc',
  deploy_software: 'hpc',
  manage_hpc_cluster: 'hpc',
  security_audit: 'hpc',
  backup_data: 'hpc',
  provision_accounts: 'admin',
  upgrade_infrastructure: 'hpc',
  train_users: 'classroom1',
  respond_to_incident: 'hpc',
  // Management
  allocate_budget: 'admin',
  hire_faculty: 'admin',
  approve_program: 'admin',
  set_policy: 'admin',
  fundraise: 'conference',
  evaluate_performance: 'admin',
  strategic_planning: 'conference',
  handle_crisis: 'admin',
  approve_grant: 'grant_office',
  negotiate_partnership: 'conference',
  review_admissions: 'admin',
  review_application: 'admin',
  // Applicant
  submit_application: 'admin',
  write_essay: 'library',
  prepare_portfolio: 'library',
  request_recommendation: 'classroom1',
  attend_info_session: 'conference',
  visit_campus: 'cafeteria',
  negotiate_offer: 'admin',
  accept_offer: 'admin',
  decline_offer: 'gate',
  wait: 'gate',
  // Coordination
  send_message: 'lounge',
  broadcast: 'conference',
  post_task: 'admin',
  claim_task: 'lounge',
  complete_task: 'lounge',
  // Default
  continue_work: 'lounge',
};

export function getBuildingPosition(buildingId: string): [number, number, number] {
  const building = CAMPUS_BUILDINGS.find(b => b.id === buildingId);
  if (!building) return [0, 0, 0];
  return [building.pos[0], 0.5, building.pos[2]];
}

export function getActionPosition(action: string): [number, number, number] {
  const buildingId = ACTION_LOCATIONS[action] || 'lounge';
  const base = getBuildingPosition(buildingId);
  // Add small random offset so characters don't stack
  const offset = () => (Math.random() - 0.5) * 4;
  return [base[0] + offset(), base[1], base[2] + offset()];
}
