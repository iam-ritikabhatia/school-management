// frappe.listview_settings['Student'] = {
//     add_fields: ['student_name', 'student_class'],

//     formatters: {
//         student_name(value) {
//             return value ? `<strong>${value}</strong>` : value;
//         }
//     },

//     onload(listview) {
//         listview.page.add_inner_button('Sort by Name', function() {
//             listview.sort_by = 'student_name';
//             listview.sort_order = 'asc';
//             listview.refresh();
//         });
//     }
// };
