
/**
 * 前台全局交互
 */
document.addEventListener("DOMContentLoaded", () => {
    initMobileNavigation();
    initCommentInteractions();
    initAuthInteractions();
    initAvatarUpload();
    initNicknameEdit();
});


/**
 * 移动端导航菜单
 */
function initMobileNavigation() {
    const toggleButton = document.querySelector(".navbar-toggle");
    const navbarMenu = document.querySelector("#navbar-menu");

    // 页面没有导航菜单时直接退出
    if (!toggleButton || !navbarMenu) {
        return;
    }

    /**
     * 关闭菜单
     */
    function closeMenu() {
        navbarMenu.classList.remove("is-open");
        toggleButton.setAttribute("aria-expanded", "false");
        toggleButton.setAttribute("aria-label", "打开导航菜单");
    }

    /**
     * 切换菜单状态
     */
    toggleButton.addEventListener("click", () => {
        const isOpen = navbarMenu.classList.toggle("is-open");

        toggleButton.setAttribute("aria-expanded", String(isOpen));
        toggleButton.setAttribute(
            "aria-label",
            isOpen ? "关闭导航菜单" : "打开导航菜单"
        );
    });

    // 点击导航链接后关闭菜单
    navbarMenu.querySelectorAll("a").forEach((link) => {
        link.addEventListener("click", closeMenu);
    });

    // 点击菜单外部时关闭菜单
    document.addEventListener("click", (event) => {
        const clickedInsideMenu = navbarMenu.contains(event.target);
        const clickedToggle = toggleButton.contains(event.target);

        if (!clickedInsideMenu && !clickedToggle) {
            closeMenu();
        }
    });

    // 从移动端切换到桌面端时关闭菜单
    window.addEventListener("resize", () => {
        if (window.innerWidth > 768) {
            closeMenu();
        }
    });

    // 按下 Escape 键关闭菜单
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            closeMenu();
            toggleButton.focus();
        }
    });
}


/**
 * 评论交互
 */
function initCommentInteractions() {
    const commentSection = document.querySelector("#comments");

    // 当前页面没有评论区域时直接退出
    if (!commentSection) {
        return;
    }

    const articleId = commentSection.dataset.articleId;
    const commentList = document.querySelector("#comment-list");
    const commentCount = document.querySelector("#comments-count");
    const commentForm = document.querySelector("#comment-form");
    const commentMessage = document.querySelector("#comment-message");

    if (!commentList || !commentCount) {
        return;
    }

    /**
     * 更新评论数量
     */
    function updateCommentCount() {
        const count = commentList.querySelectorAll(".comment-item").length;
        commentCount.textContent = `${count} 条评论`;
    }

    /**
     * 显示空评论提示
     */
    function showEmptyMessage() {
        if (commentList.querySelectorAll(".comment-item").length > 0) {
            return;
        }

        if (commentList.querySelector(".empty-comments")) {
            return;
        }

        const emptyMessage = document.createElement("div");
        emptyMessage.className = "empty-comments";
        emptyMessage.textContent = "暂无评论，欢迎参与讨论。";

        commentList.appendChild(emptyMessage);
    }

    /**
     * 创建评论 DOM
     * 使用 textContent，避免用户评论内容被当作 HTML 执行
     */
    function createCommentElement(comment) {
        const article = document.createElement("article");
        article.className = "comment-item";
        article.dataset.commentId = comment.id;

        // 评论头部
        const header = document.createElement("div");
        header.className = "comment-header";

        // 作者信息
        const authorInfo = document.createElement("div");
        authorInfo.className = "comment-author-info";

        const nickname = comment.user.nickname || "?";

        // 作者头像
        if (comment.user.avatar_url) {
            const avatar = document.createElement("img");
            avatar.className = "comment-avatar";
            avatar.src = comment.user.avatar_url;
            avatar.alt = `${nickname}的头像`;

            authorInfo.appendChild(avatar);
        } else {
            const avatarPlaceholder = document.createElement("div");
            avatarPlaceholder.className =
                "comment-avatar comment-avatar-placeholder";
            avatarPlaceholder.textContent = nickname[0];

            authorInfo.appendChild(avatarPlaceholder);
        }

        // 作者昵称
        const author = document.createElement("strong");
        author.className = "comment-author";
        author.textContent = nickname;

        authorInfo.appendChild(author);

        // 评论时间
        const time = document.createElement("time");
        time.dateTime = comment.created_at;

        const createdAt = new Date(comment.created_at);
        time.textContent = Number.isNaN(createdAt.getTime())
            ? comment.created_at
            : createdAt.toLocaleString();

        header.append(authorInfo, time);

        // 评论内容
        const content = document.createElement("div");
        content.className = "comment-content";
        content.textContent = comment.content;

        article.append(header, content);

        // 当前用户刚刚发表的评论，可以删除
        const deleteButton = document.createElement("button");
        deleteButton.type = "button";
        deleteButton.className = "comment-delete";
        deleteButton.dataset.deleteComment = comment.id;
        deleteButton.textContent = "删除";

        article.appendChild(deleteButton);

        return article;
    }

    /**
     * 发表评论
     */
    if (commentForm) {
        commentForm.addEventListener("submit", async (event) => {
            event.preventDefault();

            const textarea = commentForm.querySelector(
                '[name="content"]'
            );

            const content = textarea.value.trim();

            if (!content) {
                commentMessage.textContent = "评论内容不能为空";
                return;
            }

            if (content.length > 1000) {
                commentMessage.textContent = "评论不能超过1000个字符";
                return;
            }

            const submitButton = commentForm.querySelector(
                "#comment-submit"
            );

            submitButton.disabled = true;
            commentMessage.textContent = "正在提交...";

            try {
                const response = await fetch(
                    `/api/v1/articles/${articleId}/comments`,
                    {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json"
                        },
                        credentials: "same-origin",
                        body: JSON.stringify({
                            content: content
                        })
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.detail || "评论提交失败");
                }

                // 删除空评论提示
                const emptyMessage = commentList.querySelector(
                    ".empty-comments"
                );

                if (emptyMessage) {
                    emptyMessage.remove();
                }

                // 添加新评论
                const commentElement = createCommentElement(data);
                commentList.appendChild(commentElement);

                // 清空输入框
                commentForm.reset();

                // 更新评论数量
                updateCommentCount();

                commentMessage.textContent = "评论发表成功";

            } catch (error) {
                commentMessage.textContent = error.message;
            } finally {
                submitButton.disabled = false;
            }
        });
    }

    /**
     * 删除评论
     * 使用事件委托，兼容动态添加的评论
     */
    commentList.addEventListener("click", async (event) => {
        const button = event.target.closest("[data-delete-comment]");

        if (!button) {
            return;
        }

        const commentId = button.dataset.deleteComment;

        if (!confirm("确定删除这条评论吗？")) {
            return;
        }

        button.disabled = true;

        try {
            const response = await fetch(
                `/api/v1/comments/${commentId}`,
                {
                    method: "DELETE",
                    credentials: "same-origin"
                }
            );

            if (!response.ok) {
                let message = "删除评论失败";

                try {
                    const data = await response.json();
                    message = data.detail || message;
                } catch {
                    // 响应不是 JSON 时使用默认错误信息
                }

                throw new Error(message);
            }

            // 删除页面中的评论
            const commentItem = button.closest(".comment-item");

            if (commentItem) {
                commentItem.remove();
            }

            // 更新数量和空评论提示
            updateCommentCount();
            showEmptyMessage();

        } catch (error) {
            alert(error.message);
            button.disabled = false;
        }
    });

    // 初始化评论数量
    updateCommentCount();
}


/**
 * 登录与注册交互
 */
function initAuthInteractions() {
    const authForm = document.querySelector("[data-auth-form]");

    // 退出登录
    const logoutButton = document.querySelector("[data-logout-button]");

    if (logoutButton) {
        logoutButton.addEventListener("click", async () => {
            logoutButton.disabled = true;

            try {
                const response = await fetch("/api/v1/auth/logout", {
                    method: "POST",
                    credentials: "same-origin"
                });

                if (!response.ok) {
                    const data = await response.json();
                    throw new Error(data.detail || "退出登录失败");
                }

                window.location.href = "/";

            } catch (error) {
                alert(error.message);
                logoutButton.disabled = false;
            }
        });
    }

    // 当前页面没有认证表单时直接退出
    if (!authForm) {
        return;
    }

    const authType = authForm.dataset.authForm;
    const messageElement = authForm.querySelector(".auth-message");
    const submitButton = authForm.querySelector(".auth-submit");

    // 根据表单类型确定 API 地址
    const apiUrl = authType === "login"
        ? "/api/v1/auth/login"
        : "/api/v1/auth/register";

        // 登录页面初始化图片验证码
    const captchaImage = document.querySelector("#captcha-image");
    const captchaIdInput = document.querySelector("#captcha-id");
    const captchaRefreshButton = document.querySelector("#captcha-refresh");

    /**
     * 获取新的图片验证码
     */
    async function refreshCaptcha() {
        const response = await fetch("/api/v1/auth/captcha", {
            method: "GET",
            credentials: "same-origin",
            cache: "no-store"
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "验证码获取失败");
        }

        captchaIdInput.value = data.captcha_id;
        captchaImage.src = data.image;
    }

    if (authType === "login") {
        // 页面加载时获取验证码
        refreshCaptcha().catch((error) => {
            messageElement.textContent = error.message;
        });

        // 点击图片刷新
        captchaImage.addEventListener("click", () => {
            refreshCaptcha().catch((error) => {
                messageElement.textContent = error.message;
            });
        });

        // 点击换一张按钮刷新
        captchaRefreshButton.addEventListener("click", () => {
            refreshCaptcha().catch((error) => {
                messageElement.textContent = error.message;
            });
        });
    }
    /**
     * 提交登录或注册表单
     */
    authForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        // 获取表单字段
        const formData = new FormData(authForm);
        const formDataObject = Object.fromEntries(formData.entries());

        // 去除用户名、邮箱和昵称两端的空格
        if (formDataObject.username) {
            formDataObject.username = formDataObject.username.trim();
        }

        if (formDataObject.email) {
            formDataObject.email = formDataObject.email.trim();
        }

        if (formDataObject.nickname) {
            formDataObject.nickname = formDataObject.nickname.trim();
        }

        // 保存按钮原始文字
        const originalButtonText = submitButton.textContent;

        submitButton.disabled = true;
        submitButton.textContent = "请稍候...";
        messageElement.textContent = "";

        try {
            const response = await fetch(apiUrl, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                credentials: "same-origin",
                body: JSON.stringify(formDataObject)
            });

            const data = await response.json();

            // 处理后端返回的错误
            if (!response.ok) {
                throw new Error(
                    typeof data.detail === "string"
                        ? data.detail
                        : "操作失败，请检查输入信息"
                );
            }

            // 注册成功：提示后跳转登录页面
            if (authType === "register") {
                alert("注册成功，请登录");
                window.location.href = "/login";
                return;
            }

            // 登录成功：跳转首页
            window.location.href = "/";

                } catch (error) {
            messageElement.textContent = error.message;

            // 登录失败后刷新验证码
            if (authType === "login") {
                try {
                    await refreshCaptcha();
                } catch (captchaError) {
                    console.error("验证码刷新失败：", captchaError);
                }
            }
        } finally {
            submitButton.disabled = false;
            submitButton.textContent = originalButtonText;
        }
    });
}

/**
 * 修改当前登录用户昵称
 */
function initNicknameEdit() {
    const nicknameButtons = document.querySelectorAll(
        "[data-nickname-edit-trigger]"
    );

    if (!nicknameButtons.length) {
        return;
    }

    nicknameButtons.forEach((button) => {
        button.addEventListener("click", async () => {
            const oldNickname = button.textContent.trim();

            const input = window.prompt(
                "请输入新昵称（1-50个字符）",
                oldNickname
            );

            // 用户取消
            if (input === null) {
                return;
            }

            const nickname = input.trim();

            if (!nickname) {
                alert("昵称不能为空");
                return;
            }

            if (nickname.length > 50) {
                alert("昵称不能超过50个字符");
                return;
            }

            if (nickname === oldNickname) {
                return;
            }

            // 防止重复提交
            nicknameButtons.forEach((item) => {
                item.disabled = true;
            });

            try {
                const response = await fetch("/api/v1/users/me", {
                    method: "PUT",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({
                        nickname: nickname,
                    }),
                });

                const userData = await response.json();

                if (!response.ok) {
                    throw new Error(
                        userData.detail || "昵称修改失败"
                    );
                }

                // 同步更新页面上所有昵称按钮
                nicknameButtons.forEach((item) => {
                    item.textContent = userData.nickname;
                });

            } catch (error) {
                console.error("昵称修改失败：", error);
                alert(error.message || "昵称修改失败，请稍后重试");
            } finally {
                nicknameButtons.forEach((item) => {
                    item.disabled = false;
                });
            }
        });
    });
}

/**
 * 头像上传交互
 *
 * 上传流程：
 * 1. 上传图片到 Media 模块
 * 2. 获取媒体资源 ID
 * 3. 调用 Users 模块绑定头像
 * 4. 更新导航栏头像
 */
function initAvatarUpload() {
    const uploadTrigger = document.querySelector(
        "[data-avatar-upload-trigger]"
    );
    const fileInput = document.querySelector("#avatar-file-input");
    const message = document.querySelector("#avatar-upload-message");

    if (!uploadTrigger || !fileInput) {
        return;
    }

    const navbarUser = uploadTrigger.closest(".navbar-user");

    if (!navbarUser) {
        return;
    }

    // 点击头像，打开文件选择窗口
    uploadTrigger.addEventListener("click", () => {
        fileInput.click();
    });

    fileInput.addEventListener("change", async () => {
        const file = fileInput.files[0];

        if (!file) {
            return;
        }

        if (!file.type.startsWith("image/")) {
            if (message) {
                message.textContent = "请选择图片文件";
            }
            fileInput.value = "";
            return;
        }

        uploadTrigger.disabled = true;

        if (message) {
            message.textContent = "正在上传...";
        }

        try {
            // 第一步：上传图片
            const formData = new FormData();
            formData.append("file", file);

            const uploadResponse = await fetch(
                "/api/v1/media/images",
                {
                    method: "POST",
                    body: formData,
                }
            );

            const mediaData = await uploadResponse.json();

            if (!uploadResponse.ok) {
                throw new Error(
                    mediaData.detail || "头像上传失败"
                );
            }

            // 第二步：绑定头像资源
            const avatarResponse = await fetch(
                "/api/v1/users/me/avatar",
                {
                    method: "PUT",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({
                        avatar_asset_id: mediaData.id,
                    }),
                }
            );

            const userData = await avatarResponse.json();

            if (!avatarResponse.ok) {
                throw new Error(
                    userData.detail || "头像绑定失败"
                );
            }

            // 第三步：立即更新导航栏头像
            const oldAvatar = navbarUser.querySelector(
                ".navbar-avatar"
            );

            const newAvatar = document.createElement("img");
            newAvatar.src = userData.avatar_url || mediaData.url;
            newAvatar.alt = "用户头像";
            newAvatar.className = "navbar-avatar";

            if (oldAvatar) {
                oldAvatar.replaceWith(newAvatar);
            }

            if (message) {
                message.textContent = "头像更新成功";
            }
        } catch (error) {
            console.error("头像上传失败：", error);

            if (message) {
                message.textContent =
                    error.message || "头像更新失败，请重试";
            }
        } finally {
            uploadTrigger.disabled = false;
            fileInput.value = "";
        }
    });
}
