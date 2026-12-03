
"""测试后台管理页面"""

# ==================== GET：后台首页权限测试 ====================


def test_admin_dashboard_without_login(client):
    """未登录用户不能访问后台"""

    response = client.get("/admin/")

    assert response.status_code == 401


def test_admin_dashboard_with_normal_user(
    client,
    normal_user,
    login_user,
):
    """普通用户不能访问后台"""

    login_user(normal_user.username)

    response = client.get("/admin/")

    assert response.status_code == 403


def test_admin_dashboard_with_admin(
    client,
    admin_user,
    login_user,
):
    """管理员可以访问后台"""

    login_user(admin_user.username)

    response = client.get("/admin/")

    assert response.status_code == 200
    assert "管理总览 - 博客后台" in response.text
    assert admin_user.nickname in response.text
