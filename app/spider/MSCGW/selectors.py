"""MSC myMSC 登录页定位器。"""

LOGIN_URL = "https://www.mymsc.com/myMSC/"
AUTH_URL = "https://mscciam.b2clogin.com/mscciam.onmicrosoft.com/oauth2/v2.0/authorize"
INDEX_URL = "https://www.mymsc.com/myMSC/welcome"
LOGIN_API_URL = "http://115.236.42.234:42000/interface/api/mscgw/login"
ATTACHMENT_API_URL = "http://115.236.42.234:42000/interface//api/mscgw/get_attachment"

# myMSC 首屏先收集邮箱，再跳转到 Azure AD B2C 密码页。
LOGIN_USERNAME = "c:#UserName"
LOGIN_NEXT = "c:button.nxt-btn"
IDENTITY_USERNAME = "c:#signInName"
IDENTITY_PASSWORD = "c:#password"
IDENTITY_SUBMIT = "c:#next"
IDENTITY_ERROR_MESSAGES = "c:#api .error p"
COOKIE_ACCEPT_BUTTON = "c:#onetrust-accept-btn-handler"
COOKIE_PRIVACY_TITLE = "x://*[normalize-space()='We value your privacy']"
COOKIE_ACCEPT_ALL_BUTTON = (
    COOKIE_PRIVACY_TITLE + "/ancestor::*[.//button[normalize-space()='Accept All']][1]"
    "//button[normalize-space()='Accept All']"
)
COOKIE_BOOKINGS_PROMPT = COOKIE_PRIVACY_TITLE + " | //*[@id='onetrust-accept-btn-handler']"


EBOOKINGS_URL ="https://www.mymsc.com/myMSC/dashboard/ebookings" # 提单列表页面
CREATE_SHIPPING_INSTRUCTIONS_URL = "https://www.mymsc.com/myMSC/shippinginstructions/createshippinginstruction" #空白提单检验页面
DASHBOARD_GRAPHQL_API = "https://services.mymsc.com/dashboard/graphql"

CREATE_BOOKING_INPUT = "c:#BookingNumber"
CREATE_CHECK_BOOKING_BTN = "c:#checkBC"
CHECK_BOOKING_API = "https://www.mymsc.com/myMSC/ShippingInstructions/CheckImportShippingInstruction"
CHECK_NO_BOOKING = "x://div[@id='checkPartial']/div[1][normalize-space()='We were unable to determine the agency for the booking number.']"
CHECK_ERROR_LI = "x://div[@id='checkPartial']//li[.//span[contains(@class,'myMSC-icon-close')]]"
CREATE_BOOKING_BTN = "x://button[@id='searchBC'][normalize-space()='Create']"
RESET_CREATE_BOOKING_BTN = "x://*[@id='checkPartial']//button[normalize-space()='Reset and create']"
RESET_CREATE_SUBMIT = "c:#modalCreate"
RESET_CREATE_CANCEL = "c:#modalCreate+button"

BOOKING_SEARCH_INPUT = "c:.textSearchContainer input"
SEARCH_BUTTON = "c:.searchBar+button"
BOOKING_ROWS = "c:.MuiDataGrid-virtualScrollerRenderZone > div"
BOOKING_ROW_NUMBER = "c:.bknumber"
BOOKING_ROW_STATUS = "c:.MuiGrid-item:nth-child(3)"
BOOKING_ROW_BUTTON = "c:.buttons-container-responsive .responsive"
BOOKING_GRID_OVERLAY = "c:.MuiDataGrid-overlay"

SHIPPING_INSTRUCTIONS_URL = "https://www.mymsc.com/myMSC/shippinginstructions/shippinginstructions" # 填单页面
FREE_FORM_ESI_URL = "https://www.mymsc.com/myMSC/shippinginstructions/freeeditshippinginstructions" # 拆并单填单页面

SI_SHADOW = "c:#eSi-app"

SELECT_DOCUMENT_RADIO = "c:[data-testid=document-selection] label"
CHECKED_SELECT_DOCUMENT = "c:[data-testid='document-selection'] label:has(input:checked)"
DOCUMENT_TYPE_RADIO = "c:[data-testid=rbOrigin] label"
CHECKED_DOCUMENT_TYPE = "c:[data-testid=rbOrigin] label:has(input:checked)"
UNFREIGHTED_NUM = "c:[data-testid=qtyOriginalUnfreighted] input"
FREIGHTED_NUM = "c:[data-testid=qtyOriginalFreighted] input"
REQUESTED_COPIES_UNFREIGHTED = "c:[data-testid=chkCopyUnfreighted] input"
REQUESTED_COPIES_FREIGHTED = "c:[data-testid=chkCopyFreighted] input"
COPIES_UNFREIGHTED_NUM = "c:[data-testid=qtyCopyUnfreighted] input"
COPIES_FREIGHTED_NUM = "c:[data-testid=qtyCopyFreighted] input"



SHIPPER_EDIT_BUTTON = "x://h5[contains(text(),'Shipper')]/button"
FORWARD_EDIT_BUTTON = "x://h5[contains(text(),'Forwarding Agency')]/button"
DIALOG_NAME = "c:.party-edit-wrapper [name=name]"
DIALOG_ADDRESS_DETAILS= "c:.party-edit-wrapper [name=address]"
DIALOG_TITLE = "c:.party-edit-wrapper [name='billOfLadingData.name']"
DIALOG_ADDRESS = "c:.party-edit-wrapper [name='billOfLadingData.address']"
DIALOG_CONTACT_REFERENCE = "c:.party-edit-wrapper [name='billOfLadingData.contact']"
DIALOG_LOCATION = "c:.party-edit-wrapper [name=location]"
DIALOG_LOCATION_OPTION = "c:.MuiAutocomplete-listbox li"

SEARCH_LOCATION_API = "https://services.mymsc.com/shipping-instruction/graphql" #普通单搜索城市
SEARCH_FREE_LOCATION_API = "https://services.mymsc.com/shipping-instruction-free/graphql" #拆并单搜索城市


DIALOG_CONTACT_NAME = "c:.party-edit-wrapper [name=contactName]"
DIALOG_CONTACT_PHONE = "c:.party-edit-wrapper [name=contactPhone]"
DIALOG_CONTACT_FAX = "c:.party-edit-wrapper [name=contactFax]"
DIALOG_CONTACT_EMAIL = "c:.party-edit-wrapper [name=contactEmail]"
DIALOG_SAVE_BTN = "c:.party-edit-wrapper [data-testid=btnSavePartyEdit]"

ADD_NEW_PARTY_BUTTON = "c:#AddNewParty"

FREE_RECEIPT_LOCATION_INPUT = "c:[name='routeDetails.0.location']"
FREE_POL_LOCATION_INPUT = "c:[name='routeDetails.1.location']"
FREE_POD_LOCATION_INPUT = "c:[name='routeDetails.2.location']"
FREE_DELIVERY_LOCATION_INPUT = "c:[name='routeDetails.3.location']"

RECEIPT_INPUT = "c:[data-testid=textFieldLocation-ORIGIN]  input"
POL_INPUT = "c:[data-testid=textFieldLocation-POL]  input"
POD_INPUT = "c:[data-testid=textFieldLocation-POD]  input"
DELIVERY_INPUT = "c:[data-testid=textFieldLocation-DESTINATION]  input"

CONTAINER_ITEM = "c:[data-testid=Container-Grid] .edit-container-list"
CONTAINER_TYPE_INPUT = "c:.edit-modal-container [data-testid=container-equipment-type] input"
CONTAINER_NUM_INPUT = "c:.edit-modal-container [data-testid=txtFieldContainerNumber] input"
CONTAINER_NUM_VERIFY = "c:.edit-modal-container [data-testid=txtFieldContainerNumber]+.container-verification"
CONTAINER_SEAL_NO_INPUT = "c:.edit-modal-container [data-testid=txtFieldCarrierSeal] input"
CONTAINER_COMMENTS_INPUT = "c:.edit-modal-container [data-testid=txtFieldCommentsCtrEdit] [name=comments]"
CONTAINER_TAB = "c:[data-testid=dialogEditContainerModalContent] [data-testid='tabTabbarWrapper-Container']"
CARGO_TAB = "c:[data-testid=dialogEditContainerModalContent] [data-testid='tabTabbarWrapper-Cargo']"
CARGO_LIST = "x://*[@class='edit-cargo-list']"
CARGO_LIST_ITEMS = "x://*[@class='edit-cargo-list']/div"
CARGO_LIST_ITEM = "x://*[@class='edit-cargo-list']/div[{}]"
CARGO_CODE = "c:[data-testid=editCargoDetailsContainer] [name='selectedCargo.hsCode']"
CARGO_HS_OPTIONS = "c:[data-testid=editCargoDetailsContainer] [data-testid=harmonizedCodeContainer] .MuiAutocomplete-listbox li"
CARGO_CONFIRM = "c:[data-testid=dialogConfirm] [data-testid=btnOkConfirm]"
CARGO_DESC = "c:[data-testid=editCargoDetailsContainer] [name='selectedCargo.cargoDescription']"
CARGO_WEIGHT = "c:[data-testid=editCargoDetailsContainer] [name='selectedCargo.cargoWeightPerUnit']"
CARGO_WEIGHT_UNIT = "c:[data-testid=editCargoDetailsContainer] [name='selectedCargo.isCargoWeightInLbs']"
CARGO_WEIGHT_UNIT_TEXT = "c:[data-testid=editCargoDetailsContainer] [id='mui-component-select-selectedCargo.isCargoWeightInLbs']"
CARGO_WEIGHT_UNIT_OPTIONS = "c:[id='menu-selectedCargo.isCargoWeightInLbs'] ul li"

CARGO_VOLUME = "c:[data-testid=editCargoDetailsContainer] [name='selectedCargo.volume']"
CARGO_VOLUME_UNIT = "c:[data-testid=editCargoDetailsContainer] [name='selectedCargo.isVolumeInCubicFeet']"
CARGO_VOLUME_UNIT_TEXT = "c:[data-testid=editCargoDetailsContainer] [id='mui-component-select-selectedCargo.isVolumeInCubicFeet']"
CARGO_VOLUME_UNIT_OPTIONS = "c:[id='menu-selectedCargo.isVolumeInCubicFeet'] ul li"

CARGO_PACKAGE = "c:[data-testid=editCargoDetailsContainer] [name='selectedCargo.numberOfPackages']"
CARGO_PACKAGE_UNIT = "c:[data-testid=editCargoDetailsContainer] [data-testid='cargo-package-type'] input"
CARGO_PACKAGE_UNIT_OPTIONS = "c:.select-search-dropdown li"
CARGO_MARKS = "c:[data-testid=editCargoDetailsContainer] [name='selectedCargo.marksAndNumbers']"
CARGO_DESC = "c:[data-testid=editCargoDetailsContainer] [name='selectedCargo.cargoDescription']"
CARGO_ADD_BTN = "x://*[@data-testid='dialogActionsConfirm']//button[normalize-space()='Add Cargo']"
CONTAINER_SAVE_BTN = "x://*[@data-testid='dialogActionsConfirm']//button[normalize-space()='Save']"


PAYMENT_TYPE_RADIO = "c:[data-testid=ChargeDetails] button"
PAYMENT_TYPE_CHECKED = "c:[data-testid=ChargeDetails] .Mui-selected"
PAYMENT_LOCATION_INPUT = "c:[name=paymentElsewhereLocation]"
PAYMENT_REMARK_INPUT = "c:[name=comments]"
SAVE_BOOKING_BTN = "c:[title=Save]"
SAVE_SUCCESS_MSG = "x://*[@id='alert-dialog-description'][contains(normalize-space(),'successfully saved')]"
SAVE_SUCCESS_OK = "c:[data-testid=btnOkConfirm]"
PREVIEW_BTN = "c:[title=Preview]"
DOWNLOAD_PREVIEW_BTN = "c:#document-preview-dialog-title [aria-label=download]"
DOWNLOAD_CLOSE_BTN = "c:#document-preview-dialog-title [aria-label=close]"
SUBMIT_BTN = "c:[title=Submit]"
SUBMIT_SUCCESS_MSG = "x://*[@id='alert-dialog-title'][contains(normalize-space(),'Successfully Submitted')]"


FREE_ESI_SHADOW = "c:#free-eSi-app"
FREE_BOOKING_NUMBER = "c:[name=carrierBooking]"
FREE_AGENCY = "c:[data-testid=siTopToolbar] .custom-select input"
FREE_AGENCY_CLEAR = "c:[data-testid=siTopToolbar] .custom-select [title=Clear]"
FREE_AGENCY_OPTIONS = "c:.select-search-dropdown li"
FREE_VESSEL = "c:[name=vessel]"
FREE_VOYAGE = "c:[name=voyage]"
FREE_RECEIPT_CARRIAGE_MODE = "c:[data-testid=RouteDetails-ORIGIN] [data-testid=cmbTransportMode]"
FREE_RECEIPT_CARRIAGE_MODE_OPTIONS = "c:[id='menu-routeDetails.0.transportMode'] li"
FREE_DELIVERY_CARRIAGE_MODE = "c:[data-testid=RouteDetails-DESTINATION] [data-testid=cmbTransportMode]"
FREE_DELIVERY_CARRIAGE_MODE_OPTIONS = "c:[id='menu-routeDetails.3.transportMode'] li"
FREE_ADD_CONTAINER_BTN = "x://button[normalize-space()='Add Container']"
CONTAINER_TYPE_CLEAR = "c:.edit-modal-container [data-testid=container-equipment-type] [title=Clear]"
FREE_SAVE_BOOKING_BTN = "x://*[@title='Save as Draft']"
FREE_SUBMIT_BOOKING_BTN = "x://*[@title='Submit Request']"
FREE_SUBMIT_CONFIRM_MSG = "text=Submit to Agency"
FREE_SUBMIT_ERROR_MSG = "text=Unable to Submit"
FREE_SUBMIT_OK = "c:[data-testid=btnOkConfirm]"



SUBMIT_VGM_URL = "https://www.mymsc.com/myMSC/solas-vgm/submit-vgm"
SUBMIT_VGM_SHADOW = "c:#solas-vgm-app"
CLOSE_BUTTON = "x://button[text()='Start exploring']"
VGM_BOOKING_INPUT = 'x://input[@placeholder="Please type a valid Identifier"]'
_VGM_SIGNATURE_XPATH = '//input[@placeholder="Please type Signature Name" and not(@disabled)]'
VGM_SIGNATURE_INPUT = f"x:{_VGM_SIGNATURE_XPATH}"
VGM_SIGNATURE_ENABLED = 'c:input[placeholder="Please type Signature Name"]:enabled'
VGM_WEIGHTING_PARTY_INPUT = 'x://input[@placeholder="Please type Party Name" and not(@disabled)]'
VGM_INVALID_BOOKING_MESSAGE = "The provided qualifier is not valid"
VGM_BOOKING_VALIDATION_RESULT = (
    f'x:{_VGM_SIGNATURE_XPATH} | //p[normalize-space()="{VGM_INVALID_BOOKING_MESSAGE}"]'
)
VGM_CONTAINER_GRID = 'c:[role="grid"][aria-rowcount]'
VGM_CONTAINER_UPLOAD = "c:button#upload-template-btn"
VGM_CONTAINER_SCROLLER = 'c:[role="grid"] .MuiDataGrid-virtualScroller'
VGM_CONTAINER_ROW = 'c:[role="grid"] [role="row"][data-rowindex="{index}"]'
VGM_CONTAINER_NUMBER_CELL = ' [data-field="containerNumber"]'
VGM_CONTAINER_NUMBER_READONLY = VGM_CONTAINER_NUMBER_CELL + ":not(.MuiDataGrid-cell--editable)"
VGM_CONTAINER_WEIGHT_CELL = ' [data-field="exposedVgmWeight"]'
VGM_CONTAINER_ERROR_ICON = ' [data-testid="error-icon"]'
VGM_CONTAINER_CELL_EDITOR = ' input'
VGM_CONTAINER_UNIT = ' [data-field="exposedVgmWeightUnit"] [role="combobox"]'
VGM_CONTAINER_UNIT_OPTION = 'c:[role="listbox"] [role="option"][data-value="{unit}"]'
VGM_CONTAINER_ROW_MENU = ' [data-field="actions"] button[aria-label="more"]'
VGM_CONTAINER_ADD_ROW = 'x://li[@role="menuitem" and normalize-space()="Add Row"]'
VGM_SUBMIT_BUTTON = "x://button[@data-testid='btnSubmitVgm']"
