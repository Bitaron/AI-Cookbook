One encrypted file per host: `ansible-vault create vault/<host>.yml`, holding

```yaml
vault:
  some_key: "value"
```

Manifests refer to values as `vault:some_key`. Never commit a decrypted file.
