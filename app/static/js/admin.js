
/* ==============================
   侧边栏展开与收起
============================== */

const sidebarToggle = document.getElementById("sidebar-toggle");
const adminSidebar = document.getElementById("admin-sidebar");

if (sidebarToggle && adminSidebar) {
    sidebarToggle.addEventListener("click", () => {
        adminSidebar.classList.toggle("is-open");
    });
}


/* ==============================
   修改管理员昵称
============================== */

document.addEventListener("click", async (event) => {
    const nicknameButton = event.target.closest(
        "[data-nickname-edit-trigger]"
    );

    if (!nicknameButton) {
        return;
    }

    const oldNickname = nicknameButton.textContent.trim();

    const input = window.prompt(
        "请输入新昵称（1-50个字符）",
        oldNickname
    );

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

    nicknameButton.disabled = true;

    try {
        const response = await fetch("/api/v1/users/me", {
            method: "PUT",
            credentials: "same-origin",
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

        nicknameButton.textContent = userData.nickname;

    } catch (error) {
        console.error("昵称修改失败：", error);
        alert(error.message || "昵称修改失败，请稍后重试");

    } finally {
        nicknameButton.disabled = false;
    }
});


/* ==============================
   通知中心：获取未读通知数量
============================== */

const notificationBadge = document.getElementById(
    "notification-unread-badge"
);

if (notificationBadge) {
    fetch("/api/v1/notifications/unread-count", {
        method: "GET",
        credentials: "same-origin",
    })
        .then(response => {
            if (!response.ok) {
                throw new Error("获取未读通知数量失败");
            }

            return response.json();
        })
        .then(data => {
            const unreadCount = Number(data.unread_count || 0);

            if (unreadCount <= 0) {
                notificationBadge.hidden = true;
                return;
            }

            notificationBadge.textContent =
                unreadCount > 99 ? "99+" : String(unreadCount);

            notificationBadge.hidden = false;
        })
        .catch(error => {
            console.error("通知数量加载失败：", error);
            notificationBadge.hidden = true;
        });
}


/* ==============================
   媒体管理：复制图片 URL
============================== */

document.addEventListener("click", async (event) => {
    const copyButton = event.target.closest(".media-copy-btn");

    if (!copyButton) {
        return;
    }

    const imageUrl = copyButton.dataset.copyUrl;

    if (!imageUrl) {
        return;
    }

    try {
        if (navigator.clipboard && window.isSecureContext) {
            await navigator.clipboard.writeText(imageUrl);
        } else {
            const textarea = document.createElement("textarea");
            textarea.value = imageUrl;

            textarea.style.position = "fixed";
            textarea.style.opacity = "0";

            document.body.appendChild(textarea);
            textarea.select();

            const copied = document.execCommand("copy");
            textarea.remove();

            if (!copied) {
                throw new Error("复制失败");
            }
        }

        copyButton.textContent = "已复制！";

        setTimeout(() => {
            copyButton.textContent = "复制 URL";
        }, 1500);

    } catch (error) {
        console.error("图片 URL 复制失败：", error);
        copyButton.textContent = "复制失败";

        setTimeout(() => {
            copyButton.textContent = "复制 URL";
        }, 1500);
    }
});


/* ==============================
   文章管理：Markdown 编辑器
============================== */

const contentTextarea = document.getElementById("content");

// 初始化文章 Markdown 编辑器
let contentEditor = null;

if (contentTextarea && window.EasyMDE) {
    contentEditor = new EasyMDE({
        element: contentTextarea,
        autofocus: false,
        spellChecker: false,
        status: ["lines", "words", "cursor"],
        minHeight: "400px",
        placeholder: "请输入文章 Markdown 内容……",
        renderingConfig: {
            singleLineBreaks: false,
            codeSyntaxHighlighting: false,
        },
        toolbar: [
            "bold",
            "italic",
            "heading",
            "|",
            "quote",
            "unordered-list",
            "ordered-list",
            "|",
            "link",
            "image",
            "code",
            "table",
            "|",
            "preview",
            "side-by-side",
            "fullscreen",
            "|",
            "guide",
        ],
    });
}


/* ==============================
   文章管理：媒体库图片选择器
============================== */

const coverImageInput = document.getElementById("cover_image");

const coverImagePreview = document.getElementById(
    "cover-image-preview"
);

const coverImagePreviewImg = document.getElementById(
    "cover-image-preview-img"
);

const openMediaPickerButton = document.getElementById(
    "open-media-picker"
);

const insertContentImageButton = document.getElementById(
    "insert-content-image"
);

const closeMediaPickerButton = document.getElementById(
    "close-media-picker"
);

const mediaPickerModal = document.getElementById(
    "media-picker-modal"
);

const mediaPickerTitle = mediaPickerModal?.querySelector(
    ".media-picker-header h3"
);

// 当前弹窗用途：cover 表示封面，content 表示正文
let mediaPickerMode = "cover";

if (mediaPickerModal && closeMediaPickerButton) {

    function openMediaPicker(mode) {
        mediaPickerMode = mode;

        if (mediaPickerTitle) {
            mediaPickerTitle.textContent =
                mode === "cover" ? "选择封面图片" : "选择正文图片";
        }

        mediaPickerModal.hidden = false;
    }

    function closeMediaPicker() {
        mediaPickerModal.hidden = true;
    }

    function updateCoverPreview(imageUrl) {
        if (
            !coverImageInput ||
            !coverImagePreview ||
            !coverImagePreviewImg
        ) {
            return;
        }

        const url = imageUrl.trim();

        if (!url) {
            coverImagePreview.hidden = true;
            coverImagePreviewImg.removeAttribute("src");
            return;
        }

        coverImagePreviewImg.src = url;
        coverImagePreview.hidden = false;
    }

    // 打开封面图片选择器
    if (openMediaPickerButton) {
        openMediaPickerButton.addEventListener("click", () => {
            openMediaPicker("cover");
        });
    }

    // 打开正文图片选择器
    if (insertContentImageButton && contentTextarea) {
        insertContentImageButton.addEventListener("click", () => {
            openMediaPicker("content");
        });
    }

    // 关闭媒体库
    closeMediaPickerButton.addEventListener("click", closeMediaPicker);

    // 点击弹窗外部关闭
    mediaPickerModal.addEventListener("click", (event) => {
        if (event.target === mediaPickerModal) {
            closeMediaPicker();
        }
    });

    // 选择媒体库图片
    mediaPickerModal.addEventListener("click", (event) => {
        const imageButton = event.target.closest(".media-picker-item");

        if (!imageButton) {
            return;
        }

        const imageUrl = imageButton.dataset.imageUrl;
        const imageAlt = imageButton.dataset.imageAlt || "博客图片";

        if (!imageUrl) {
            return;
        }

        if (mediaPickerMode === "cover") {

            // 设置封面图片
            if (coverImageInput) {
                coverImageInput.value = imageUrl;
                updateCoverPreview(imageUrl);
            }

        } else if (mediaPickerMode === "content") {

            // 生成 Markdown 图片语法
            const markdown = `![${imageAlt}](${imageUrl})`;

            if (contentEditor) {
                // 在 Markdown 编辑器当前光标位置插入图片语法
                contentEditor.codemirror.replaceSelection(markdown);

                // 恢复编辑器焦点
                contentEditor.codemirror.focus();
            }
        }

        closeMediaPicker();
    });

    // 监听封面图片地址变化
    if (coverImageInput) {
        coverImageInput.addEventListener("input", () => {
            updateCoverPreview(coverImageInput.value);
        });

        updateCoverPreview(coverImageInput.value);
    }
}


/* ==============================
   文章管理：表单提交
============================== */

// 提交文章前验证正文，并同步 Markdown 源码
if (contentEditor && contentTextarea) {
    const articleEditForm = contentTextarea.closest("form");

    if (articleEditForm) {
        articleEditForm.addEventListener("submit", (event) => {
            const content = contentEditor.value().trim();

            if (!content) {
                event.preventDefault();
                alert("文章正文不能为空。");
                contentEditor.codemirror.focus();
                return;
            }

            // 将编辑器内容同步回原 textarea
            contentEditor.codemirror.save();
        });
    }
}


/* ==============================
   About 管理：头像与正文图片
============================== */

const aboutAvatarInput = document.getElementById(
    "about-avatar-asset-id"
);

const aboutAvatarPreview = document.getElementById(
    "about-avatar-preview-img"
);

const aboutAvatarPlaceholder = document.getElementById(
    "about-avatar-placeholder"
);

const openAboutMediaPickerButton = document.getElementById(
    "open-about-media-picker"
);

const closeAboutMediaPickerButton = document.getElementById(
    "close-about-media-picker"
);

const clearAboutAvatarButton = document.getElementById(
    "clear-about-avatar"
);

const aboutMediaPickerModal = document.getElementById(
    "about-media-picker-modal"
);

const aboutMediaPickerTitle = document.getElementById(
    "about-media-picker-title"
);

// 正文图片相关元素
const aboutContentTextarea = document.getElementById("about-content");

const uploadAboutContentImageButton = document.getElementById(
    "upload-about-content-image"
);

const insertAboutContentImageButton = document.getElementById(
    "insert-about-content-image"
);

const aboutContentImageFile = document.getElementById(
    "about-content-image-file"
);

const aboutImageUploadStatus = document.getElementById(
    "about-image-upload-status"
);

// 当前 About 媒体库用途：avatar 表示头像，content 表示正文
let aboutMediaPickerMode = "avatar";


if (
    aboutAvatarInput &&
    aboutAvatarPreview &&
    aboutAvatarPlaceholder &&
    openAboutMediaPickerButton &&
    closeAboutMediaPickerButton &&
    clearAboutAvatarButton &&
    aboutMediaPickerModal
) {

    /* ---------- 弹窗控制 ---------- */

    function openAboutMediaPicker(mode = "avatar") {
        aboutMediaPickerMode = mode;

        if (aboutMediaPickerTitle) {
            aboutMediaPickerTitle.textContent =
                mode === "avatar" ? "选择个人头像" : "选择正文图片";
        }

        aboutMediaPickerModal.hidden = false;
    }

    function closeAboutMediaPicker() {
        aboutMediaPickerModal.hidden = true;
    }


    /* ---------- 头像预览 ---------- */

    function updateAboutAvatarPreview(imageUrl) {
        if (imageUrl) {
            aboutAvatarPreview.src = imageUrl;
            aboutAvatarPreview.hidden = false;
            aboutAvatarPlaceholder.hidden = true;
        } else {
            aboutAvatarPreview.removeAttribute("src");
            aboutAvatarPreview.hidden = true;
            aboutAvatarPlaceholder.hidden = false;
        }
    }


    /* ---------- Markdown 图片插入 ---------- */

    function insertAboutMarkdownImage(imageUrl, imageAlt = "图片") {
        if (!aboutContentTextarea || !imageUrl) {
            return false;
        }

        const markdown = `![${imageAlt}](${imageUrl})`;

        const start = aboutContentTextarea.selectionStart;
        const end = aboutContentTextarea.selectionEnd;

        // 检查插入后是否超过正文最大长度
        const currentLength = aboutContentTextarea.value.length;
        const selectedLength = end - start;
        const nextLength = currentLength - selectedLength + markdown.length;

        if (nextLength > aboutContentTextarea.maxLength) {
            showAboutUploadStatus(
                "图片语法插入后会超过 5000 字符限制，请先精简正文。",
                true
            );
            return false;
        }

        // 在光标位置插入 Markdown 图片语法
        aboutContentTextarea.setRangeText(
            markdown,
            start,
            end,
            "end"
        );

        // 恢复焦点
        aboutContentTextarea.focus();

        // 通知浏览器正文内容已经变化
        aboutContentTextarea.dispatchEvent(
            new Event("input", { bubbles: true })
        );

        return true;
    }


    /* ---------- 上传状态提示 ---------- */

    function showAboutUploadStatus(message, isError = false) {
        if (!aboutImageUploadStatus) {
            return;
        }

        aboutImageUploadStatus.textContent = message;
        aboutImageUploadStatus.classList.toggle("is-error", isError);
    }


    /* ---------- 将新图片加入当前媒体库 ---------- */

    function appendAboutMediaItem(media) {
        const dialog = aboutMediaPickerModal.querySelector(
            ".media-picker-dialog"
        );

        if (!dialog || !media.id || !media.url) {
            return;
        }

        let grid = dialog.querySelector(".media-picker-grid");

        // 如果之前媒体库为空，先创建图片网格
        if (!grid) {
            const emptyState = dialog.querySelector(".media-picker-empty");

            if (emptyState) {
                emptyState.remove();
            }

            grid = document.createElement("div");
            grid.className = "media-picker-grid";

            dialog.appendChild(grid);
        }

        // 创建媒体库图片按钮
        const button = document.createElement("button");
        button.type = "button";
        button.className =
            "media-picker-item about-media-picker-item";

        button.dataset.mediaId = String(media.id);
        button.dataset.imageUrl = media.url;
        button.dataset.imageAlt = media.original_filename || "图片";

        const img = document.createElement("img");
        img.src = media.url;
        img.alt = media.original_filename || "图片";

        const span = document.createElement("span");
        span.textContent = media.original_filename || "未命名图片";

        button.appendChild(img);
        button.appendChild(span);

        // 将新图片放到媒体库最前面
        grid.prepend(button);
    }


    /* ---------- 打开头像选择器 ---------- */

    openAboutMediaPickerButton.addEventListener("click", () => {
        openAboutMediaPicker("avatar");
    });


    /* ---------- 打开正文图片选择器 ---------- */

    if (insertAboutContentImageButton) {
        insertAboutContentImageButton.addEventListener("click", () => {
            openAboutMediaPicker("content");
        });
    }


    /* ---------- 关闭媒体库 ---------- */

    closeAboutMediaPickerButton.addEventListener(
        "click",
        closeAboutMediaPicker
    );

    aboutMediaPickerModal.addEventListener("click", (event) => {
        if (event.target === aboutMediaPickerModal) {
            closeAboutMediaPicker();
        }
    });


    /* ---------- 选择媒体库图片 ---------- */

    aboutMediaPickerModal.addEventListener("click", (event) => {
        const imageButton = event.target.closest(
            ".about-media-picker-item"
        );

        if (!imageButton) {
            return;
        }

        const mediaId = imageButton.dataset.mediaId;
        const imageUrl = imageButton.dataset.imageUrl;
        const imageAlt = imageButton.dataset.imageAlt || "图片";

        if (!imageUrl) {
            return;
        }

        if (aboutMediaPickerMode === "avatar") {

            if (!mediaId) {
                return;
            }

            // 保存头像资源 ID
            aboutAvatarInput.value = mediaId;

            // 更新头像预览
            updateAboutAvatarPreview(imageUrl);

        } else if (aboutMediaPickerMode === "content") {

            // 在正文光标位置插入 Markdown 图片
            insertAboutMarkdownImage(imageUrl, imageAlt);
        }

        closeAboutMediaPicker();
    });


    /* ---------- 清除头像 ---------- */

    clearAboutAvatarButton.addEventListener("click", () => {
        // 使用 clear 明确表示清除头像
        aboutAvatarInput.value = "clear";

        updateAboutAvatarPreview(null);
    });


    /* ---------- 上传正文图片 ---------- */

    if (
        uploadAboutContentImageButton &&
        aboutContentImageFile &&
        aboutContentTextarea
    ) {

        // 点击上传按钮，打开本地文件选择框
        uploadAboutContentImageButton.addEventListener("click", () => {
            aboutContentImageFile.click();
        });

        // 用户选择图片后开始上传
        aboutContentImageFile.addEventListener("change", async () => {
            const file = aboutContentImageFile.files[0];

            if (!file) {
                return;
            }

            // 前端先检查文件类型
            const allowedTypes = [
                "image/jpeg",
                "image/png",
                "image/webp"
            ];

            if (!allowedTypes.includes(file.type)) {
                showAboutUploadStatus(
                    "仅支持 JPG、PNG、WEBP 格式的图片。",
                    true
                );

                aboutContentImageFile.value = "";
                return;
            }

            // 前端检查文件大小：5 MB
            const maxSize = 5 * 1024 * 1024;

            if (file.size > maxSize) {
                showAboutUploadStatus(
                    "图片不能超过 5 MB。",
                    true
                );

                aboutContentImageFile.value = "";
                return;
            }

            // 准备上传
            const formData = new FormData();
            formData.append("file", file);

            uploadAboutContentImageButton.disabled = true;
            showAboutUploadStatus("正在上传图片……");

            try {
                const response = await fetch("/api/v1/media/images", {
                    method: "POST",
                    credentials: "same-origin",
                    body: formData
                });

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(
                        data.detail || "图片上传失败，请稍后重试。"
                    );
                }

                if (!data.url || !data.id) {
                    throw new Error("服务器返回的图片信息不完整。");
                }

                // 上传成功后，将图片插入正文
                const inserted = insertAboutMarkdownImage(
                    data.url,
                    data.original_filename || file.name
                );

                // 同步加入媒体库，方便之后再次选择
                appendAboutMediaItem(data);

                if (inserted) {
                    showAboutUploadStatus("图片上传成功，已插入正文。");
                }

            } catch (error) {
                console.error("About 正文图片上传失败：", error);

                showAboutUploadStatus(
                    error.message || "图片上传失败，请稍后重试。",
                    true
                );

            } finally {
                uploadAboutContentImageButton.disabled = false;

                // 清空文件选择框，允许再次选择同一张图片
                aboutContentImageFile.value = "";
            }
        });
    }
}


/* ==============================
   管理后台：退出登录
============================== */

const adminLogoutButton = document.querySelector(
    "[data-logout-button]"
);

if (adminLogoutButton) {
    adminLogoutButton.addEventListener("click", async () => {
        adminLogoutButton.disabled = true;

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
            alert(error.message || "退出登录失败，请稍后重试");
            adminLogoutButton.disabled = false;
        }
    });
}
