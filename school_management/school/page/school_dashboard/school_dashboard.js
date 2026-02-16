frappe.pages['school-dashboard'].on_page_load = function(wrapper) {

    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'School Dashboard',
        single_column: true
    });

    load_dashboard(page);
};

function load_dashboard(page) {

    frappe.call({
        method: "school_management.api.get_dashboard_data",
        callback: function(r) {

            const data = r.message || {};

            page.body.html(`
                <div style="display:flex; gap:20px;">

                    <div class="card">
                        <h3>Total Students</h3>
                        <p>${data.total_students || 0}</p>
                    </div>

                    <div class="card">
                        <h3>Total Teachers</h3>
                        <p>${data.total_teachers || 0}</p>
                    </div>

                    <div class="card">
                        <h3>Avg Attendance %</h3>
                        <p>${data.avg_attendance || 0}%</p>
                    </div>

                </div>

                <div id="attendance_chart"></div>
            `);

            render_chart(data.avg_attendance);
        }
    });
}

function render_chart(avg) {

    new frappe.Chart("#attendance_chart", {
        data: {
            labels: ["Attendance"],
            datasets: [
                { values: [avg] }
            ]
        },
        type: "percentage"
    });
}
