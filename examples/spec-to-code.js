const fs = require('fs');

class CodeGenerator {
  constructor(spec) {
    this.spec = spec;
  }

  generateController() {
    let code = `export class ${this.spec.name}Controller {\n`;
    
    for (const endpoint of this.spec.endpoints) {
      code += this.generateEndpoint(endpoint);
    }
    
    code += '}';
    return code;
  }

  generateEndpoint(endpoint) {
    const method = endpoint.method.toLowerCase();
    const path = endpoint.path;
    const handler = endpoint.handler;
    
    return `
  async ${handler}(req, res) {
    try {
      // Validate request
      const { error, value } = this.validate(req.body);
      if (error) return res.status(400).json(error);
      
      // Execute business logic
      const result = await this.service.${handler}(value);
      res.json(result);
    } catch (err) {
      res.status(500).json({ error: err.message });
    }
  }
`;
  }
}

module.exports = CodeGenerator;
