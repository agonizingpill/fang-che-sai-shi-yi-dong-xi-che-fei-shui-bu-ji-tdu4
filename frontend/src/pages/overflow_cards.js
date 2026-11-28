        import {workspace} from '../workspace.js';
        import {el} from '../dom.js';

        const page = {
  "title": "稳健距离与补膜复查",
  "module": "溢漏异常与人工处置",
  "caption": "溢漏异常与人工处置",
  "detail": "在无标签桶样中找出偏离工位历史的捕集差额，人工确认修补记录。",
  "path": "/overflow_cards",
  "columns": [
    {
      "name": "code",
      "label": "编号"
    },
    {
      "name": "reading",
      "label": "桶样"
    },
    {
      "name": "distance",
      "label": "平方稳健距离"
    },
    {
      "name": "cutoff",
      "label": "留出阈值"
    },
    {
      "name": "state",
      "label": "处置状态"
    },
    {
      "name": "token",
      "label": "计算凭据"
    }
  ],
  "layout": "split",
  "view": "grid",
  "actions": [
    {
      "name": "score_leak",
      "label": "计算桶样稳健距离",
      "path": "/overflow_cards/score-leak",
      "fields": [
        {
          "name": "reading",
          "label": "桶样号",
          "kind": "text",
          "initial": "WC-X"
        }
      ],
      "help": "按同工位读数做 Minimum Covariance Determinant 估计。",
      "roles": [
        "operator",
        "reviewer"
      ],
      "success": "已写入"
    },
    {
      "name": "open_overflow",
      "label": "登记溢漏异常卡",
      "path": "/overflow_cards/open-overflow",
      "fields": [
        {
          "name": "code",
          "label": "异常卡号",
          "kind": "text",
          "initial": "LEAK-24"
        },
        {
          "name": "token",
          "label": "计算凭据",
          "kind": "token",
          "initial": ""
        }
      ],
      "help": "把异常分数挂接到桶样，转交现场复核。",
      "roles": [
        "operator",
        "reviewer"
      ],
      "success": "已写入"
    },
    {
      "name": "confirm_patch",
      "label": "记录膜边修补复查",
      "path": "/overflow_cards/confirm-patch",
      "fields": [
        {
          "name": "ticket",
          "label": "异常卡号",
          "kind": "text",
          "initial": "LEAK-24"
        },
        {
          "name": "reason",
          "label": "查验单",
          "kind": "text",
          "initial": "PATCH-17 已补膜压边"
        }
      ],
      "help": "完成复查后才能转运。",
      "roles": [
        "reviewer"
      ],
      "success": "已写入"
    }
  ]
};

        export const {title} = page;
        export const key = "overflow_cards";
        export async function render(root, role) {
          await workspace(root, role, page);

        }
