"""SNLWY  登录页定位器。"""

LOGIN_URL = "https://ibs.sinolines.com/#/login"
INDEX_URL = "https://ibs.sinolines.com/#/search-service/quick-search"
FREE_TIME_URL = "https://ibs.sinolines.com/#/equipment-control/late-fee"
INDEX_API_URL = "https://ibs.sinolines.com/admin-api/system/fileManage/page"

LOGIN_API_URL = "http://115.236.42.234:42000/interface/api/mscgw/login"
ATTACHMENT_API_URL = "http://115.236.42.234:42000/interface//api/mscgw/get_attachment"

# SNLWY 官网登录表单：用户名、密码与登录按钮。
LOGIN_USERNAME = "x://*[contains(@class, 'login-form')]//input[@placeholder='请输入用户名']"
LOGIN_PASSWORD = "x://*[contains(@class, 'login-form')]//input[@type='password']"
LOGIN_SUBMIT = "x://*[contains(@class, 'login-form')]//*[contains(@class, 'submit-btn')]//button"
LOGIN_TAG_DOM = "x://*[contains(@class, 'user-info')]//button[normalize-space()='登录']"  # 是否登录标识

BOOKING_URL =  "https://ibs.sinolines.com/#/export/booking"
BOOKING_LIST_API = "https://ibs.sinolines.com/admin-api/system/soManage/pageSo"

DIALOG_CANCEL_BTN= "x://*[contains(@class,'el-dialog__body')]//button[normalize-space(.)='取消']"
# 查询类型可能记住上次的「提单号」；点击可见 wrapper，不点击隐藏的只读 input。
BOOKING_SEARCH_TYPE = (
    "x://input[@id='query-field-queryType']"
    "/ancestor::*[contains(@class,'el-select__wrapper')][1]"
)
# 等查询类型切换完成后，再定位同组右侧输入框。
BOOKING_SEARCH_INPUT = (
    "x://*[contains(@class,'base-query__group-container')]"
    "[.//*[contains(@class,'el-select__placeholder')][normalize-space()='{search_type}']]"
    "//*[contains(@class,'base-query__group-field--last')]//input[contains(@class,'el-input__inner')]"
)
SEARCH_BUTTON = "x://*[contains(@class,'query-condition')]//button[normalize-space()='查询']"
BOOKING_ROW = "c:.cmg-grid__body-rows>div:nth-child(1)"
BOOKING_ROW_NO = "c:.cmg-grid__body-rows>div:nth-child(1) .booking-no button"
BOOKING_ACTION_BAR = "x://*[contains(@class,'cmg-grid__body-rows')]/div[1]//*[contains(@class,'action-bar')]"
# 菜单项可能内嵌 span；禁用状态也可能标在父级菜单项上。
CREATE_BL_ACTION = (
    "*[normalize-space()='生成提单' and not(*[normalize-space()='生成提单'])]"
    "[not(ancestor-or-self::*[@disabled or @aria-disabled='true' or contains(@class,'disabled')])]"
)
OPEN_BL_NO_BTN = BOOKING_ACTION_BAR + "//" + CREATE_BL_ACTION
BOOKING_MORE_BTN = (
    BOOKING_ACTION_BAR
    # 官网实际文字为“更多...”，同时兼容无省略号和中文省略号。
    + "//*[translate(normalize-space(),'.…','')='更多' and "
    "(self::button or self::a or not(*[translate(normalize-space(),'.…','')='更多']))]"
)
BOOKING_ACTION_POPUPS = "x://*[contains(concat(' ',normalize-space(@class),' '),' action-bar-popover ')]"
POPUP_CREATE_BL_BTN = "x:.//" + CREATE_BL_ACTION
BOOKING_CHECK_API = "https://ibs.sinolines.com/admin-api/system/soAmendApply/checkOperation"
CREATE_BL_URL = "https://ibs.sinolines.com/#/export/lading/create"

RECEIPT_TEXT = "x://*[contains(@class,'header-container')]//*[contains(@class,'spe-item')][contains(normalize-space(),'接货地')]//*[contains(@class,'el-form-item__content')]/div//*[contains(@class,'form-value')]"
POL_TEXT = "x://*[contains(@class,'header-container')]//*[contains(@class,'spe-item')][contains(normalize-space(),'装货港')]//*[contains(@class,'el-form-item__content')]/div//*[contains(@class,'form-value')]"
POD_TEXT = "x://*[contains(@class,'header-container')]//*[contains(@class,'spe-item')][contains(normalize-space(),'卸货港')]//*[contains(@class,'el-form-item__content')]/div//*[contains(@class,'form-value')]"
DELIVERY_TEXT = "x://*[contains(@class,'header-container')]//*[contains(@class,'spe-item')][contains(normalize-space(),'目的地')]//*[contains(@class,'el-form-item__content')]/div//*[contains(@class,'form-value')]"

RECEIPT_EDIT = "x://*[contains(@class,'header-container')]//*[contains(@class,'spe-item')][contains(normalize-space(),'接货地')]//*[contains(@class,'edit-action')]"
POL_EDIT = "x://*[contains(@class,'header-container')]//*[contains(@class,'spe-item')][contains(normalize-space(),'装货港')]//*[contains(@class,'edit-action')]"
POD_EDIT = "x://*[contains(@class,'header-container')]//*[contains(@class,'spe-item')][contains(normalize-space(),'卸货港')]//*[contains(@class,'edit-action')]"
DELIVERY_EDIT = "x://*[contains(@class,'header-container')]//*[contains(@class,'spe-item')][contains(normalize-space(),'目的地')]//*[contains(@class,'edit-action')]"

PORT_SELECT = "x://*[contains(@class,'el-popper')][not(contains(@style,'display: none'))][contains(normalize-space(),'修改描述')]//input[contains(@class,'el-select__input')]"
PORT_OPTIONS = "x://*[contains(@class,'el-popper')][not(contains(@style,'display: none')) and not(contains(@style,'display:none'))]//ul/li"
PORT_SUBMIT = "x://*[contains(@class,'el-popper')][not(contains(@style,'display: none')) and not(contains(@style,'display:none'))]//button[normalize-space()='确定']"

RELEASE_MODE_SELECT = "c:.sign-order .el-select__wrapper"
RELEASE_MODE_OPTIONS = "x://*[contains(@class,'el-popper')][not(contains(@style,'display: none')) and not(contains(@style,'display:none'))]//*[contains(@class,'sign-type-option')]/div"
# 选中后 input.value 仍为空，真正的展示在 placeholder 里，例如 T、电放、签发 1 份。
RELEASE_MODE_TEXT = "c:.sign-order .el-select__placeholder"
HBL_NO = "x://*[contains(@class,'el-form-item__label')][normalize-space()='House B/L No.']/following-sibling::*[1]//input"
IEC_NO = "x://*[contains(@class,'el-form-item__label')][normalize-space()='进出口注册号']/following-sibling::*[1]//*[contains(@class,'cm-content')]"
IEC_NO_CLEAR = "x://*[contains(@class,'el-form-item__label')][normalize-space()='进出口注册号']/following-sibling::*[1]//*[contains(@class,'textarea-clear-icon')]"


def customer_info_selector(section: str, label: str, part: str | None = None, from_parent: bool = False) -> str:
    """按 区块名、字段标签、子元素路径 构造客户信息区块选择器。

    part 为字段内部的 XPath 片段，例如：
    - 文本内容: "*[contains(@class,'cm-content')]"
    - 清除按钮: "*[contains(@class,'textarea-clear-icon')]"
    - 复选框: "label[normalize-space()='提单中显示']"
    part 为空时直接定位表单内容区，用于只读文本。
    from_parent 为 True 时，从 label 的父元素（表单项）的相邻元素开始查找。
    名称兼容旧版完整标签；地址的复选框可位于标签内或内容区。
    """
    label_match = f"normalize-space()='{label}' or *[normalize-space()='{label}']"
    if label in {"发货人名称", "收货人名称", "通知方名称"}:
        label_match += " or normalize-space()='名称'"
    anchor = "//*[contains(@class,'el-form-item__label')]" f"[{label_match}]"
    if from_parent:
        anchor += "/parent::*/following-sibling::*[1]"
    elif part is None:
        anchor += "/following-sibling::*[contains(@class,'el-form-item__content')][1]"
    elif part.startswith("label["):
        # 地址打印开关已移入标签，电话/传真/邮箱开关仍位于内容区。
        anchor += "/parent::*"
    else:
        anchor += "/following-sibling::*[1]"
    return (
        "x://*[contains(concat(' ',normalize-space(@class),' '),' customer-info ')]"
        f"[contains(normalize-space(),'{section}')]"
        + anchor
        + (f"//{part}" if part is not None else "")
    )

COUNTRY_OPTIONS = "x://*[contains(@class,'el-popper')][not(contains(@style,'display: none')) and not(contains(@style,'display:none'))]//ul/li/div/span[1]"


def cargo_content_selector(label: str, part: str) -> str:
    """按货物信息标签定位 .cargo-content 内的输入节点。

    先匹配 el-form-item__label 文本，再取相邻内容节点，最后定位 part。
    part 为 following-sibling 内的 XPath 片段，例如：
    - 富文本: "*[contains(@class,'cm-content')]"
    - 清除按钮: "*[contains(@class,'textarea-clear-icon')]"
    - 文本域: "*[contains(@class,'el-textarea__inner')]"
    - 下拉输入: "*[contains(@class,'el-select__input')]"
    - 数字输入: "*[contains(@class,'el-input__inner')]"
    """
    return (
        "x://*[contains(@class,'cargo-content')]"
        f"//*[contains(@class,'el-form-item__label')][normalize-space()='{label}']"
        "/following-sibling::*[1]"
        f"//{part}"
    )


def cargo_content_text_selector(label: str) -> str:
    """定位货物信息里没有输入框、只展示文本的表单项，例如包装代码。"""
    return (
        "x://*[contains(@class,'cargo-content')]"
        f"//*[contains(@class,'el-form-item__label')][normalize-space()='{label}']"
        "/following-sibling::*[contains(@class,'el-form-item__content')]"
    )


HS_CODE_OPTIONS = (
    "x://*[contains(@class,'el-popper')][contains(@class,'hscode-select')]"
    "[not(contains(@style,'display: none')) and not(contains(@style,'display:none'))]"
    "//li[contains(@class,'el-select-dropdown__item')]"
)

ADD_CONTAINER_BTN = "x://*[contains(@class,'container-title__actions')]//button[normalize-space()='添加箱']"
CONTAINER_DIALOG = "c:.si-container-modal"
CNTR_TAB = "c:#tab-CNTR"
CONTAINER_ROWS = (
    "x://*[contains(@class,'cntr-card')]"
    "//*[contains(@class,'el-table__body-wrapper')]"
    "//table[contains(@class,'el-table__body')]//tr[td[2]//p[1]]"
)
DELETE_FIRST_CONTAINER_BTN = (
    "x:(" + CONTAINER_ROWS.removeprefix("x:") + ")[1]"
    "/td[4]/descendant::i[contains(@class,'el-icon')][2]"
)
CONTAINER_BOOKING_MISMATCH = (
    "x://div[contains(concat(' ',normalize-space(@class),' '),' cell ')]"
    "//div[contains(concat(' ',normalize-space(@class),' '),' flex-1 ')]"
    "[contains(normalize-space(),'与订舱单不匹配')]"
)
VGM_TAB = "c:#tab-VGM"
DIALOG_ADD_CONTAINER_BTN = "c:.si-container-modal .add-cntr-btn"
DIALOG_CONFIRM_BTN = "x://*[contains(@class,'si-container-modal')]//footer//button[normalize-space()='确定']"
DIALOG_VGM_BTN = "x://*[contains(@class,'si-container-modal')]//button[contains(normalize-space(),'添加 VGM')]"
CONTAINER_TYPE_MISMATCH_CONTINUE = (
    "x://*[contains(@class,'el-message-box')][contains(@class,'container-no-match-box')]"
    "//button[normalize-space()='继续']"
)


def container_dialog_selector(label: str, part: str) -> str:
    """按添加箱弹窗里的字段标签定位输入节点。"""
    return (
        "x://*[contains(@class,'si-container-modal')]"
        f"//*[contains(@class,'el-form-item__label')][normalize-space()='{label}']"
        "/following-sibling::*[1]"
        f"//{part}"
    )


def container_row_selector(container_no: str) -> str:
    """按完整箱号定位箱详情行，避免前缀相同的箱号误匹配。

    箱列表不在 #pane-CNTR 内，页签节点是空的，表格在 .cntr-card 里。
    """
    if "'" not in container_no:
        literal = f"'{container_no}'"
    elif '"' not in container_no:
        literal = f'"{container_no}"'
    else:
        literal = 'concat(' + ',"\'",'.join(f"'{part}'" for part in container_no.split("'")) + ')'
    return (
        "x://*[contains(@class,'cntr-card')]"
        "//*[contains(@class,'el-table__body-wrapper')]"
        "//*[contains(@class,'el-table__body')]"
        f"//tr[./td[2]//p[1][normalize-space()={literal}]]"
    )
ELEMENT_SELECT_OPTIONS = "x://*[contains(@class,'el-popper')][not(contains(@style,'display: none')) and not(contains(@style,'display:none'))]//ul/li"
SECOND_NOTIFY_CHECK = "x://*[contains(@class,'customer-info')]//label[normalize-space()='第二通知人']"
TO_ORDER_CHECK = "x://*[contains(@class,'customer-info')][contains(normalize-space(),'收货人信息')]//label[normalize-space()='TO ORDER']"
SAMEASCONSIGNEE_CHECK = "x://*[contains(@class,'customer-info')][contains(normalize-space(),'通知人信息')]//label[normalize-space()='SAME AS CONSIGNEE']"


def requirement_group_selector(group: str) -> str:
    """定位提单页某一组要求。装船、订舱、货物要求都用 booking-req-group。"""
    return (
        "x://*[contains(@class,'si-detail')]"
        "//*[contains(@class,'booking-req-group')]"
        f"[./*[contains(@class,'group-title')][normalize-space()='{group}']]"
    )


def requirement_checkbox_selector(group: str, option: str) -> str:
    """按组标题和选项文本定位复选框 label。

    真正的 input 没有尺寸，不能点。含电池在订舱要求和货物要求里各有一个，
    必须先限定到对应组。
    """
    return (
        requirement_group_selector(group)
        + f"//label[contains(@class,'el-checkbox')][normalize-space()='{option}']"
    )


def requirement_option_selector(group: str) -> str:
    """定位某一组要求里的全部复选框 label。"""
    return (
        requirement_group_selector(group)
        + "//label[contains(@class,'el-checkbox')]"
    )


def requirement_checked_selector(group: str) -> str:
    """定位某一组要求里已勾选的复选框 label。"""
    return (
        requirement_group_selector(group)
        + "//label[contains(@class,'el-checkbox') and contains(@class,'is-checked')]"
    )


SURCHARGE_ROWS = (
    "x://*[contains(@class,'summary-col')]"
    "[.//span[contains(normalize-space(),'运费及附加费')]]"
    "//*[contains(@class,'el-table__body-wrapper')]"
    "//tbody/tr"
)


def surcharge_row_selector(index: int) -> str:
    """按表格从上到下的序号定位运费及附加费行，index 从 0 开始。"""
    return (
        "x://*[contains(@class,'summary-col')]"
        "[.//span[contains(normalize-space(),'运费及附加费')]]"
        "//*[contains(@class,'el-table__body-wrapper')]"
        f"//tbody/tr[{index + 1}]"
    )


def surcharge_payment_selector(index: int) -> str:
    """指定付款方式。点外层 el-select，不点没有尺寸的 input。"""
    return (
        surcharge_row_selector(index)
        + "//*[contains(@class,'el-select--default')]"
    )


def surcharge_print_selector(index: int) -> str:
    """是否打印。第一行没有这个复选框。"""
    return surcharge_row_selector(index) + "//label[contains(@class,'el-checkbox')]"


DISCHARGE_YARD_SELECT = (
    "x://*[contains(@class,'el-form-item__label')][normalize-space()='选择指定的堆场']"
    "/following-sibling::*[1]//*[contains(@class,'el-select__wrapper')]"
)
DISCHARGE_YARD_SELECTED = (
    DISCHARGE_YARD_SELECT
    + "//*[contains(@class,'el-select__placeholder') and not(contains(@class,'is-transparent'))]"
)

ATTACHMENT_ADD = "x://*[contains(@class,'additional-attach')]//*[contains(@class,'add-box')]"
ATTACHMENT_LIST = "x://*[contains(@class,'additional-attach')]//*[contains(@class,'attachment-list')]"
ATTACHMENT_ITEMS = ATTACHMENT_LIST + "//*[contains(concat(' ',normalize-space(@class),' '),' attach-item ')]"
ATTACHMENT_DELETE_FIRST = (
    "x:(" + ATTACHMENT_ITEMS.removeprefix("x:") + ")[1]"
    "//i[contains(concat(' ',normalize-space(@class),' '),' icon-delete ')]"
)
UPLOAD_DIALOG = "c:.upload-dialog"
UPLOAD_TYPE_SELECT = "x://*[contains(@class,'upload-dialog')]//*[contains(@class,'el-select--default')]"
UPLOAD_TYPE_OPTIONS = (
    "x://*[contains(@class,'el-popper')]"
    "[not(contains(@style,'display: none')) and not(contains(@style,'display:none'))]"
    "//li[contains(@class,'el-select-dropdown__item')]"
)
UPLOAD_FILE_DRAGGER = "x://*[contains(@class,'upload-dialog')]//*[contains(@class,'el-upload-dragger')]"
UPLOAD_CONFIRM = (
    "x://*[contains(@class,'upload-dialog')]"
    "//button[normalize-space()='确定' and not(contains(@class,'is-disabled'))]"
)


def notification_email_selector(part: str) -> str:
    """定位接收通知邮箱。标签里带必填星号，用包含匹配。"""
    return (
        "x://*[contains(@class,'tag-input-popover-row')]"
        "[.//*[contains(@class,'el-form-item__label')][contains(normalize-space(),'接收通知邮箱')]]"
        f"//{part}"
    )

SAVE_BUTTON = "x://button[normalize-space()='存为草稿']"
SUBMIT_BUTTON = "x://button[normalize-space()='提交']"
SUBMIT_CONFIRM_BUTTON = "x://div[contains(@class,'el-message-box')][.//*[contains(text(),'是否提交')]]//button[.//span[normalize-space()='确定']]"
ATTACH_BUTTON = "x://button[normalize-space()='预览件']"

# FREE TIME查询结果与底部待提交区共用虚拟表格，必须限定区域。
FREE_TIME_QUERY = "x://div[contains(@class,'late-fee-query')]"
FREE_TIME_MODE = FREE_TIME_QUERY + "//*[contains(@class,'query-mode')]"
FREE_TIME_BL = FREE_TIME_QUERY + "//*[contains(@class,'query-identity')]//input"
FREE_TIME_BL_NOTICES = "c:.el-message--warning, .el-message--error"
FREE_TIME_PORT = FREE_TIME_QUERY + "//*[contains(@class,'query-port') and contains(@class,'el-select')]"
FREE_TIME_TYPES = FREE_TIME_QUERY + "//*[contains(@class,'query-types')]"
FREE_TIME_SEARCH = FREE_TIME_QUERY + "//button[normalize-space()='查询']"
FREE_TIME_ADD = "x://button[normalize-space()='添加申请']"
FREE_TIME_DRAFT = "x://aside[@aria-label='待提交申请']"
FREE_TIME_SUBMIT = FREE_TIME_DRAFT + "//button[normalize-space()='提交']"
FREE_TIME_RESULTS = "x://div[@role='grid'][not(ancestor::aside)]"
FREE_TIME_DRAFT_GRID = FREE_TIME_DRAFT + "//div[@role='grid']"


def free_time_xpath_literal(value: str) -> str:
    """行ID含下发提单号，兼容单引号和双引号。"""
    if "'" not in value:
        return f"'{value}'"
    return 'concat(' + ',"\'",'.join(f"'{part}'" for part in value.split("'")) + ')'


def free_time_row_selector(row_id: str, *, draft: bool = False) -> str:
    root = FREE_TIME_DRAFT_GRID if draft else FREE_TIME_RESULTS
    return root + f"//div[@data-row-id={free_time_xpath_literal(row_id)}]"


def free_time_cell_selector(row: str, column: int, part: str) -> str:
    return row + f"//*[@role='gridcell' and @aria-colindex='{column}']//{part}"


# 签单及打印 / 保函上传。操作菜单可能通过 Teleport 挂到 body。
SIGN_PRINT_URL = "https://ibs.sinolines.com/#/export/sign-print"
SIGN_PRINT_LIST_API = "https://ibs.sinolines.com/admin-api/system/sign/pageNew"
LOI_SEARCH_TYPE = "x://input[@id='query-field-NOFilterType']/ancestor::*[contains(@class,'el-select__wrapper')][1]"
LOI_SEARCH_INPUT = "c:#query-field-NOFilterValue"
LOI_SEARCH_BUTTON = "c:.base-query__actions button.base-query__search-btn"
LOI_ALL_TAB = "c:#tab-ALL"
LOI_DIALOG = "c:.guarantee-upload-dialog"
LOI_DIALOG_CANCEL = "x:.//footer//button[normalize-space(.)='取消']"
LOI_DIALOG_CONFIRM = "x://div[contains(@class,'guarantee-upload-dialog')]//footer//button[normalize-space(.)='确定']"
LOI_TYPE_INPUT = "c:.guarantee-upload-dialog .guarantee-upload__type-select input[role=combobox]"
LOI_TYPE_SELECT = "c:.guarantee-upload-dialog .guarantee-upload__type-select .el-select__wrapper"
LOI_DIALOG_TITLE = "c:.guarantee-upload-dialog .cmc-dialog__title"
LOI_UPLOAD_ACTION = (
    "*[normalize-space()='上传保函' and not(*[normalize-space()='上传保函'])]"
    "[not(ancestor-or-self::*[@disabled or @aria-disabled='true' or contains(@class,'disabled')])]"
)


def loi_row_selector(bl_no: str) -> str:
    return (
        "x://div[contains(concat(' ',normalize-space(@class),' '),' cmg-grid__center-cells-row ')]"
        f"[.//*[@data-full={free_time_xpath_literal(bl_no)}]]"
    )


def loi_group_selector(file_type: str) -> str:
    return (
        "x://div[contains(concat(' ',normalize-space(@class),' '),' guarantee-upload-dialog ')]"
        "//div[contains(concat(' ',normalize-space(@class),' '),' guarantee-upload__group ')]"
        "[.//*[contains(@class,'guarantee-upload__group-name')]"
        f"/span[1][normalize-space()={free_time_xpath_literal(file_type)}]]"
    )

