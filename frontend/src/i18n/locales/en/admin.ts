export const admin = {
  admin: {
    platform: 'Platform', sectionDesc: { companies: 'Every company on the platform, its subscription and seats.', users: 'All logins across companies: access, passwords and memberships.', payments: 'Payments recorded for all companies.', security: 'Recent sign-in attempts, newest first.' },
    companies: 'Companies', users: 'Users', newCompany: 'New company', newUser: 'New user', search: 'Search by name or email',
    companyName: 'Company name', owner: 'Owner', ownerName: 'Owner full name', members_one: '{{count}} member', members_other: '{{count}} members',
    created: 'Created', rename: 'Rename', renamed: 'Company renamed', companyCreated: 'Company created',
    noCompany: 'No company (platform only)', company: 'Company', userCreated: 'User created', active: 'Active', inactive: 'Deactivated',
    superadmin: 'Superadmin', activate: 'Activate', deactivate: 'Deactivate', makeSuperadmin: 'Make superadmin', removeSuperadmin: 'Remove superadmin',
    updated: 'User updated', addToCompany: 'Add to company', removeFromCompany: 'Remove from {{company}}', membershipAdded: 'Added to company',
    membershipRemoved: 'Removed from company', emptyUsers: 'No users yet', emptyCompanies: 'No companies yet', actions: 'Actions', status: 'Status',
    clear: {
      action: 'Clear records', title: 'Clear the records of {{name}}', done: 'Company records deleted',
      deletes: 'Will be deleted', keeps: 'Stays as it is', keepsList: 'the company, its subscription and payments, users, passwords and memberships, pipelines and stages, fields, lost reasons, roles, teams and integrations',
      contacts: 'Contacts', companies: 'Client companies', deals: 'Deals', activities: 'Tasks, calls and notes', leads: 'Instagram leads', events: 'History entries',
      typeName: 'Type the company name to confirm', nothing: 'This company has no records.',
    },
    remove: {
      action: 'Delete company', title: 'Delete {{name}} completely', done: 'Company deleted',
      alsoDeletes: 'Also deleted: the company with its subscription and payments, pipelines and settings, memberships, and the logins that belong only to this company.',
      keeps: 'Superadmins and users who also belong to another company keep their logins.',
    },
  },
  gate: {
    title: 'Set your own password', subtitle: 'Your administrator gave you a temporary password. Choose a new one to continue.',
    save: 'Save and continue', done: 'Password saved — welcome!',
  },
  login: { askAdmin: 'Don’t have a login? Ask your administrator.' },
}
